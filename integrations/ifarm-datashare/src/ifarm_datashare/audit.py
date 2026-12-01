"""What iFarm sent, what was submitted, and what the registry stored, per event.

For each event the audit writes one JSON line to <audit_directory>/<date>.jsonl
and one summary line to the log. It compares field by field:

- received: fields iFarm filled in, and fields it sent empty;
- translated: values changed by registry_api.value_maps (e.g. Urea -> UREA);
- required_empty: fields the form requires that are still empty;
- not_on_form: fields iFarm sent that the form has no place for (dropped);
- unverified_codes: coded fields (lists such as CROP_SEASON) sent without a
  translation, so the value may not be one of the registry's codes;
- stored: each submitted field read back from the registry and compared;
  mismatched lists any value stored differently from how it was sent.

The audit never stops processing: a failure to audit is logged and skipped.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from .models import DatashareEvent
from .values import Translation

logger = logging.getLogger(__name__)

# Fields the registry writes itself; never compared.
SYSTEM_FIELDS = frozenset({"internal_record_id", "link_internal_record_id"})


@dataclass(frozen=True)
class Column:
    required: str  # "yes", "conditional" or ""
    source: str | None  # code list name for a coded field, e.g. "CROP_SEASON"


class FormCatalog:
    """Field rules of each intake form, read once from the registry."""

    def __init__(self, submitter) -> None:
        self.submitter = submitter
        self._forms: dict[str, dict[str, dict[str, Column]]] = {}

    def sections(self, share_id: str) -> dict[str, dict[str, Column]]:
        """Record key (e.g. cs_harvest_details) -> field -> Column."""
        if share_id not in self._forms:
            stage = self.submitter.config.form_mapping.get(share_id) or {}
            keys = {
                str(cfg.get("section_id")): key for key, cfg in (stage.get("sections") or {}).items()
            }
            form = self.submitter._post(
                "/intake-form-metadata/render_intake_form",
                {"form_id": stage.get("form_id"), "register_id": stage.get("register_id")},
                once=False,
            )
            self._forms[share_id] = parse_form(form, keys)
        return self._forms[share_id]


def parse_form(form: dict[str, Any], keys: dict[str, str]) -> dict[str, dict[str, Column]]:
    sections: dict[str, dict[str, Column]] = {}
    for tab in form.get("tabs") or []:
        for section in tab.get("sections") or []:
            key = keys.get(str(section.get("section_id")))
            if key is None:
                continue
            fields: dict[str, Column] = {}
            for widget in _widgets(section.get("section_ui_schema")):
                columns = widget.get("widget-data-columns")
                if columns:
                    for column in columns:
                        fields[str(column.get("column-key"))] = _column(column)
                else:
                    fields[str(widget.get("widget-id"))] = _column(widget)
            sections[key] = fields
    return sections


def _widgets(node: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        if "widget-id" in node:
            return [node]
        for value in node.values():
            found.extend(_widgets(value))
    elif isinstance(node, list):
        for value in node:
            found.extend(_widgets(value))
    return found


def _column(widget: dict[str, Any]) -> Column:
    required = "yes" if widget.get("widget-required") is True else ""
    options = widget.get("widget-data-options") or {}
    actions = options.get("actions", [options]) if isinstance(options, dict) else []
    if not required and any(isinstance(a, dict) and a.get("action") == "require" for a in actions):
        required = "conditional"
    source = widget.get("widget-data-source") or {}
    code_list = None
    if source.get("type") == "api":
        params = source.get("params") or {}
        code_list = params.get("attribute_id") or (
            f"geography {params['level_id']}" if params.get("level_id") else source.get("endpoint")
        )
    elif source.get("type") == "static":
        code_list = "fixed options"
    return Column(required=required, source=code_list)


class Auditor:
    def __init__(self, directory: Path, catalog: FormCatalog | None, submitter=None) -> None:
        self.directory = directory
        self.catalog = catalog
        self.submitter = submitter

    def record(
        self,
        received: DatashareEvent,
        sent: DatashareEvent,
        *,
        outcome: str,
        reason: str | None = None,
        translations: list[Translation] | None = None,
        submission_id: str | None = None,
        sent_rows: dict[str, list[dict[str, Any]]] | None = None,
    ) -> dict[str, Any] | None:
        try:
            report = self._report(
                received, sent, outcome, reason, translations or [], submission_id, sent_rows or {}
            )
            self._write(report)
            logger.info("audit %s", summary_line(report))
            return report
        except Exception as exc:  # the audit must never stop processing
            logger.warning("audit skipped event_id=%s: %s", received.event_id, exc)
            return None

    def _report(self, received, sent, outcome, reason, translations, submission_id, sent_rows):
        form: dict[str, dict[str, Column]] = {}
        if self.catalog is not None:
            try:
                form = self.catalog.sections(received.share_id)
            except Exception as exc:
                logger.warning("form rules unavailable share_id=%s: %s", received.share_id, exc)
        stored_sections: dict[str, list[dict[str, Any]]] = {}
        report: dict[str, Any] = {
            "at": datetime.now(timezone.utc).isoformat(),
            "event_id": received.event_id,
            "share_id": received.share_id,
            "moment": received.moment,
            "record_code": received.record_code,
            "outcome": outcome,
            "reason": reason,
            "submission_id": submission_id,
        }
        if submission_id and self.submitter is not None:
            stored = self.submitter.read_submission(submission_id)
            report["application_reference"] = stored.get("application_reference")
            report["draft_status"] = stored.get("draft_status")
            keys = {
                str(cfg.get("section_id")): key
                for key, cfg in (
                    (self.submitter.config.form_mapping.get(received.share_id) or {}).get("sections") or {}
                ).items()
            }
            for section in stored.get("section_payloads") or []:
                key = keys.get(str(section.get("section_id")))
                if key:
                    stored_sections[key] = section.get("records") or []

        by_section: dict[str, Any] = {}
        for key, rows in received.record.items():
            if not isinstance(rows, list):
                continue
            columns = form.get(key, {})
            sent_section = (sent.record.get(key) or []) if isinstance(sent.record.get(key), list) else []
            entry: dict[str, Any] = {
                "rows": len(rows),
                "received": sorted({f for r in rows if isinstance(r, dict) for f, v in r.items() if _filled(v)}),
                "sent_empty": sorted({f for r in rows if isinstance(r, dict) for f, v in r.items() if not _filled(v)}),
            }
            if columns:
                if key == "crop_farmer_lookup":
                    known = set(columns) | {"fayda_fan_id", "fayda_fin"}
                else:
                    known = set(columns)
                entry["not_on_form"] = sorted(
                    {f for r in rows if isinstance(r, dict) for f in r} - known - SYSTEM_FIELDS
                )
                entry["required_empty"] = sorted(
                    {
                        f
                        for r in sent_section
                        if isinstance(r, dict)
                        for f, c in columns.items()
                        if c.required == "yes" and not _filled(_farmer_value(r, f))
                    }
                )
                translated_fields = {t.field for t in translations if t.section == key}
                entry["unverified_codes"] = sorted(
                    {
                        f"{f}={_short(r[f])} ({columns[f].source})"
                        for r in sent_section
                        if isinstance(r, dict)
                        for f in r
                        if f in columns
                        and columns[f].source not in (None, "fixed options")
                        and _filled(r[f])
                        and f not in translated_fields
                    }
                )
            entry["translated"] = [
                {"field": t.field, "from": t.original, "to": t.value} for t in translations if t.section == key
            ]
            if key in sent_rows:
                entry.update(_compare(sent_rows[key], stored_sections.get(key, [])))
            elif submission_id:
                entry["stored"] = "not submitted"
            by_section[key] = entry
        report["sections"] = by_section
        report["totals"] = {
            "received": sum(len(s["received"]) for s in by_section.values()),
            "stored_ok": sum(s.get("stored_ok", 0) for s in by_section.values()),
            "compared": sum(s.get("compared", 0) for s in by_section.values()),
            "mismatched": sum(len(s.get("mismatched", [])) for s in by_section.values()),
            "required_empty": sum(len(s.get("required_empty", [])) for s in by_section.values()),
            "not_on_form": sum(len(s.get("not_on_form", [])) for s in by_section.values()),
            "translated": sum(len(s["translated"]) for s in by_section.values()),
            "unverified_codes": sum(len(s.get("unverified_codes", [])) for s in by_section.values()),
        }
        return report

    def _write(self, report: dict[str, Any]) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / f"{report['at'][:10]}.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(report, ensure_ascii=False, default=str) + "\n")


def _compare(sent: list[dict[str, Any]], stored: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {str(r.get("internal_record_id")): r for r in stored if isinstance(r, dict)}
    compared = ok = 0
    mismatched: list[dict[str, Any]] = []
    missing_rows = 0
    for row in sent:
        target = by_id.get(str(row.get("internal_record_id")))
        if target is None:
            missing_rows += 1
            continue
        for name, value in row.items():
            if name in SYSTEM_FIELDS or not _filled(value):
                continue
            compared += 1
            actual = _farmer_value(target, name)
            if _same(value, actual):
                ok += 1
            else:
                mismatched.append({"field": name, "sent": value, "stored": actual})
    result: dict[str, Any] = {"compared": compared, "stored_ok": ok, "mismatched": mismatched}
    if missing_rows:
        result["rows_not_found"] = missing_rows
    return result


def _farmer_value(row: dict[str, Any], name: str) -> Any:
    # The registry stores the Fayda ID as fayda_fan_id (16 digits) or fayda_fin (12).
    if name == "fayda_id" and not _filled(row.get("fayda_id")):
        return row.get("fayda_fan_id") or row.get("fayda_fin")
    return row.get(name)


def _same(sent: Any, stored: Any) -> bool:
    if isinstance(sent, list) or isinstance(stored, list):
        return sorted(map(_norm, _as_list(sent))) == sorted(map(_norm, _as_list(stored)))
    return _norm(sent) == _norm(stored)


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _norm(value: Any) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    try:
        # Exact: 1.4 and "1.40" match, 1.4 and 1.3999999999999999 do not.
        number = Decimal(repr(value) if isinstance(value, float) else str(value).strip())
        if number.is_finite():
            return format(number.normalize(), "f")
    except (InvalidOperation, ValueError):
        pass
    text = "".join(str(value).split()).lower()
    # A date stored with a time part still matches its date.
    return text[:10] if len(text) > 10 and text[4:5] == "-" and text[10:11] == "t" else text


def _filled(value: Any) -> bool:
    return value is not None and value != "" and value != []


def _short(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value
    return text if len(text) <= 40 else text[:37] + "..."


def summary_line(report: dict[str, Any]) -> str:
    t = report["totals"]
    parts = [
        f"event_id={report['event_id']}",
        f"share={report['share_id']}",
        f"outcome={report['outcome']}",
    ]
    if report.get("reason"):
        parts.append(f"reason={report['reason']}")
    if report.get("application_reference"):
        parts.append(f"ref={report['application_reference']}")
    parts.append(f"received={t['received']}")
    if t["compared"]:
        parts.append(f"stored={t['stored_ok']}/{t['compared']}")
    for name in ("mismatched", "required_empty", "not_on_form", "translated", "unverified_codes"):
        if t[name]:
            fields = sorted(
                {
                    (item["field"] if isinstance(item, dict) else str(item).split("=")[0])
                    for s in report["sections"].values()
                    for item in s.get(name, [])
                }
            )
            parts.append(f"{name}={t[name]}[{','.join(fields)}]")
    return " ".join(parts)
