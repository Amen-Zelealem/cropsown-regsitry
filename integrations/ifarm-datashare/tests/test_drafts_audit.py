"""Value translations, draft intakes and the received-vs-stored audit."""
import json
from pathlib import Path

from ifarm_datashare.audit import Auditor, Column, _compare, parse_form, summary_line
from ifarm_datashare.models import DatashareEvent
from ifarm_datashare.populate import EventPopulator
from ifarm_datashare.registry_intake import (
    RegistryIntakeSubmitter,
    SubmitResult,
    parse_registry_intake_config,
)
from ifarm_datashare.values import apply_value_maps

FAN = "1234568948465649"


def _event(farmer_id=None, event_id="e1", **details):
    return DatashareEvent.from_dict({
        "schema": "s", "share_id": "harvesting", "moment": "planned", "event_id": event_id,
        "record": {
            "crop_farmer_lookup": [{"farmer_id": farmer_id, "fayda_fan_id": FAN}],
            "cs_common_intake_season": [{"crop_year": "2026", "production_season": "meher"}],
            "cs_harvest_details": [{"commodity": "Tef", "fertilizer_type": "Urea",
                                    "cluster_status": ["approved"], **details}],
        },
    })


class Registry(RegistryIntakeSubmitter):
    """The real submitter over an in-memory registry: saves, finalizes, reads back."""

    def __init__(self, **cfg):
        raw = {"enabled": True, "base_url": "http://r", **cfg}
        super().__init__(parse_registry_intake_config(raw, fallback_timeout=1, fallback_retries=1,
                                                      fallback_bearer_token="t"))
        self.saved, self.finalized, self.calls = {}, [], []
        self.config.form_mapping.update({"harvesting": {
            "form_id": "f", "register_id": "r",
            "sections": {"crop_farmer_lookup": {"section_id": "lookup", "section_register_id": "r"},
                         "cs_common_intake_season": {"section_id": "season", "section_register_id": "r"},
                         "cs_harvest_details": {"section_id": "harvest", "section_register_id": "h"}}}})

    def _post(self, path, payload, *, once):
        self.calls.append(path.rsplit("/", 1)[-1])
        if path.endswith("save_intake_form_submission"):
            sid = payload["submission_id"] or f"sub-{len(self.saved) + 1}"
            self.saved.setdefault(sid, {})[payload["section_id"]] = [dict(r) for r in payload["section_payload"]]
            return {"submission_id": sid}
        if path.endswith("finalize_intake_form_submission"):
            self.finalized.append(payload["submission_id"])
            return {}
        if path.endswith("get_intake_form_submission"):
            sid = payload["submission_id"]
            return {"application_reference": "REF-1", "draft_status": "DRAFT",
                    "section_payloads": [{"section_id": k, "records": v} for k, v in self.saved[sid].items()]}
        if path.endswith("render_intake_form"):
            return {"tabs": [{"sections": [
                {"section_id": "season", "section_ui_schema": {"widgets": [
                    {"widget-id": "crop_year", "widget-required": True},
                    {"widget-id": "production_season", "widget-required": True,
                     "widget-data-source": {"type": "api", "params": {"attribute_id": "CROP_SEASON"}}}]}},
                {"section_id": "harvest", "section_ui_schema": {"widgets": [
                    {"widget-id": "t", "widget-data-columns": [
                        {"column-key": "commodity", "widget-required": True,
                         "widget-data-source": {"type": "api", "params": {"attribute_id": "CROP_COMMODITY"}}},
                        {"column-key": "harvest_date", "widget-required": True},
                        {"column-key": "fertilizer_type",
                         "widget-data-source": {"type": "api", "params": {"attribute_id": "FERTILIZER_TYPE"}}},
                        {"column-key": "cluster_status",
                         "widget-data-source": {"type": "api", "params": {"attribute_id": "CLUSTER_STATUS"}}}]}]}}]}]}
        raise AssertionError(path)


MAPS = {"value_maps": {"fertilizer_type": {"Urea": "UREA"}, "commodity": {"tef": "6"},
                       "production_season": {"Meher": "Meher"}}}


def _populator(tmp_path: Path, registry: Registry) -> EventPopulator:
    from ifarm_datashare.audit import FormCatalog
    return EventPopulator(tmp_path / "approval_queue", tmp_path / "direct_applied",
                          registry_submitter=registry, drafts_directory=tmp_path / "drafts",
                          auditor=Auditor(tmp_path / "audit", FormCatalog(registry), registry))


def _audit_lines(tmp_path: Path) -> list[dict]:
    return [json.loads(l) for p in sorted((tmp_path / "audit").glob("*.jsonl"))
            for l in p.read_text(encoding="utf-8").splitlines()]


def test_value_maps_translate_case_insensitively_and_item_by_item():
    cfg = parse_registry_intake_config(MAPS | {"value_maps": {**MAPS["value_maps"], "cluster_status": {"approved": "CLUSTERED"}}},
                                       fallback_timeout=1, fallback_retries=1, fallback_bearer_token=None)
    event, changes = apply_value_maps(_event(), cfg.value_maps)
    row = event.record["cs_harvest_details"][0]
    assert row["commodity"] == "6" and row["fertilizer_type"] == "UREA"
    assert row["cluster_status"] == ["CLUSTERED"]
    assert event.record["cs_common_intake_season"][0]["production_season"] == "Meher"
    assert {c.field for c in changes} == {"commodity", "fertilizer_type", "cluster_status", "production_season"}


def test_missing_farmer_id_saved_as_draft_then_completed(tmp_path: Path):
    registry = Registry(missing_farmer_id="draft", **MAPS)
    populator = _populator(tmp_path, registry)

    first = populator.populate(_event(), require_approval=False)
    assert first.mode == "draft" and first.created
    note = json.loads(first.path.read_text(encoding="utf-8"))
    assert note["draft_reason"] == "farmer_id_missing" and note["farmer_included"] is False
    assert set(registry.saved["sub-1"]) == {"season", "harvest"}  # no Farmer lookup section
    assert registry.finalized == []

    # Redelivered with the Farmer ID still missing: stays a draft, nothing sent.
    calls = len(registry.calls)
    assert populator.populate(_event(), require_approval=False).created is False
    assert len(registry.calls) == calls

    # The Farmer ID is known now (e.g. iFarm resent it): the draft is completed.
    done = populator.populate(_event("FR-000000000001"), require_approval=False)
    assert done.mode == "direct" and done.created
    assert set(registry.saved["sub-1"]) == {"season", "harvest", "lookup"}
    assert registry.finalized == ["sub-1"]
    assert not first.path.exists()
    assert json.loads(done.path.read_text(encoding="utf-8"))["completed_from_draft"] == "farmer_id_missing"


def test_finalize_off_keeps_every_intake_a_draft(tmp_path: Path):
    registry = Registry(finalize=False)
    result = _populator(tmp_path, registry).populate(_event("FR-000000000001"), require_approval=False)
    assert result.mode == "draft"
    assert json.loads(result.path.read_text(encoding="utf-8"))["draft_reason"] == "finalize_disabled"
    assert registry.finalized == []


def test_hold_mode_is_still_the_default(tmp_path: Path):
    registry = Registry()
    result = _populator(tmp_path, registry).populate(_event(), require_approval=False)
    assert result.mode == "held"
    assert registry.saved == {}
    assert _audit_lines(tmp_path)[0]["outcome"] == "held"


def test_audit_reads_back_and_reports_every_gap(tmp_path: Path):
    registry = Registry(missing_farmer_id="draft", **MAPS)
    _populator(tmp_path, registry).populate(_event(harvest_date=None), require_approval=False)

    [report] = _audit_lines(tmp_path)
    assert report["outcome"] == "draft" and report["application_reference"] == "REF-1"
    harvest = report["sections"]["cs_harvest_details"]
    assert harvest["stored_ok"] == harvest["compared"] == 3
    assert harvest["mismatched"] == []
    assert harvest["required_empty"] == ["harvest_date"]
    assert harvest["sent_empty"] == ["harvest_date"]
    assert {t["field"] for t in harvest["translated"]} == {"commodity", "fertilizer_type"}
    # Coded but not translated: may not be one of the registry's codes.
    assert harvest["unverified_codes"] == ['cluster_status=["approved"] (CLUSTER_STATUS)']
    assert report["sections"]["crop_farmer_lookup"]["stored"] == "not submitted"
    line = summary_line(report)
    assert "outcome=draft" in line and "stored=5/5" in line and "required_empty=1[harvest_date]" in line


def test_compare_spots_a_value_stored_differently():
    sent = [{"internal_record_id": "a", "qty": 12.5, "date": "2026-11-22", "status": ["X"], "name": "Kalu"}]
    stored = [{"internal_record_id": "a", "qty": "12.50", "date": "2026-11-22T00:00:00", "status": ["X"], "name": "Kal"}]
    result = _compare(sent, stored)
    assert result["compared"] == 4 and result["stored_ok"] == 3
    assert result["mismatched"] == [{"field": "name", "sent": "Kalu", "stored": "Kal"}]


def test_parse_form_reads_required_and_coded_columns():
    form = Registry()._post("/intake-form-metadata/render_intake_form", {}, once=True)
    sections = parse_form(form, {"season": "cs_common_intake_season", "harvest": "cs_harvest_details"})
    assert sections["cs_common_intake_season"]["production_season"] == Column("yes", "CROP_SEASON")
    assert sections["cs_harvest_details"]["harvest_date"] == Column("yes", None)


def test_decimal_numbers_are_sent_as_exact_text():
    from ifarm_datashare.registry_intake import prepare_section_rows
    [row] = prepare_section_rows("cs_sowing_details", [{"area_sown": 1.4, "qty": 0.1, "count": 3, "flag": True,
                                                       "items": [2.5], "name": "x"}], root_id="r")
    assert row["area_sown"] == "1.4" and row["qty"] == "0.1" and row["items"] == ["2.5"]
    assert row["count"] == 3 and row["flag"] is True and row["name"] == "x"


def test_audit_catches_a_number_stored_with_float_noise():
    noisy = "1.399999999999999911182158029987476766109466552734375"
    result = _compare([{"internal_record_id": "a", "area_sown": "1.4"}],
                      [{"internal_record_id": "a", "area_sown": noisy}])
    assert result["mismatched"] == [{"field": "area_sown", "sent": "1.4", "stored": noisy}]
    assert _compare([{"internal_record_id": "a", "area_sown": 1.4}],
                    [{"internal_record_id": "a", "area_sown": "1.40"}])["mismatched"] == []
