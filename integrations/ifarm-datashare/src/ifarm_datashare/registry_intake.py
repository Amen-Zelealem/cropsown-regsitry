from __future__ import annotations

import json
import os
import time
import uuid
import logging
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from typing import Any, Callable
from urllib import error, request

from .auth import TokenError, TokenProvider
from .models import DatashareEvent

CLIENT_SECRET_ENV = "IFARM_REGISTRY_CLIENT_SECRET"

DETAILS_BY_SHARE_ID = {
    "planning": "cs_planning_details",
    "cultivation": "cs_cultivation_details",
    "sowing": "cs_sowing_details",
    "harvesting": "cs_harvest_details",
}

SEASON_BY_SHARE_ID = {
    "planning": "cs_intake_season",
    "cultivation": "cs_common_intake_season",
    "sowing": "cs_common_intake_season",
    "harvesting": "cs_common_intake_season",
}

OPTIONAL_SECTIONS_BY_SHARE_ID = {
    "planning": ("cs_cluster_details",),
    "cultivation": ("cs_cultivation_cluster_details",),
    "sowing": ("cs_infestation_details",),
}

INFESTATION_CONTEXT_FIELDS = frozenset({"land_id", "cluster_name", "cluster_status", "commodity"})

NOT_FOUND_SUBMISSION_CODE = "REG-ERR-008"

ROOT_SECTION_KEYS = frozenset(
    {"crop_farmer_lookup", "cs_intake_season", "cs_common_intake_season"}
)

logger = logging.getLogger(__name__)

RESOLVE_PATH = "/oan/farmer-reference/resolve"
NOT_FOUND_CODES = frozenset({
    "FARMER_REFERENCE_NOT_FOUND",
    "FARMER_REFERENCE_SOURCE_NOT_APPROVED",
    "FARMER_REFERENCE_IDENTITY_MISMATCH",
})


def farmer_identity_issue(event: DatashareEvent) -> str | None:
    """Why the registry would refuse this event's Farmer lookup, or None when it is complete."""
    rows = _as_rows(event.record.get("crop_farmer_lookup"))
    if not rows:
        return "farmer_lookup_missing"
    for row in rows:
        if not _filled(row.get("farmer_id")):
            return "farmer_id_missing"
    return None


def _exact_number(value: Any) -> Any:
    if isinstance(value, float):
        return repr(value)  # the shortest text that is exactly this value: 1.4 -> "1.4"
    if isinstance(value, list):
        return [_exact_number(item) for item in value]
    return value


def _choice(value: Any, allowed: tuple[str, ...], name: str) -> str:
    chosen = str(value or allowed[0]).strip().lower()
    if chosen not in allowed:
        raise ValueError(f"registry_api.{name} must be one of {', '.join(allowed)}; got {value!r}")
    return chosen


def _value_maps(raw: Any) -> dict[str, dict[str, Any]]:
    if not raw:
        return {}
    if not isinstance(raw, dict) or not all(isinstance(v, dict) for v in raw.values()):
        raise ValueError("registry_api.value_maps must map a field name to {iFarm value: registry code}")
    return {str(k): {str(a).strip().lower(): b for a, b in v.items()} for k, v in raw.items()}


def _filled(value: Any) -> bool:
    return value is not None and str(value).strip() != ""


def _fayda_pair(row: dict[str, Any]) -> tuple[str | None, str | None]:
    """(FAN, FIN) of a Farmer lookup row; fayda_id is either, told apart by length."""
    fan = _digits(row.get("fayda_fan_id"))
    fin = _digits(row.get("fayda_fin"))
    other = _digits(row.get("fayda_id"))
    if other and not (fan or fin):
        if len(other) == 12:
            fin = other
        else:
            fan = other
    return fan, fin


def _digits(value: Any) -> str | None:
    if not _filled(value):
        return None
    return "".join(str(value).split())


@dataclass(frozen=True)
class RegistryIntakeConfig:
    enabled: bool
    base_url: str
    sender_app_mnemonic: str
    timeout_seconds: int
    retry_attempts: int
    bearer_token: str | None
    form_mapping: dict[str, Any]
    farmer_lookup: bool = False
    missing_farmer_id: str = "hold"
    finalize: bool = True
    value_maps: dict[str, dict[str, Any]] = field(default_factory=dict)
    token_url: str | None = None
    client_id: str | None = None
    client_secret: str | None = None
    kebele_codes: str | None = None


def parse_registry_intake_config(
    raw: dict[str, Any],
    *,
    fallback_timeout: int,
    fallback_retries: int,
    fallback_bearer_token: str | None,
) -> RegistryIntakeConfig:
    enabled = bool(raw.get("enabled", False))
    base_url = str(raw.get("base_url") or "").rstrip("/")
    sender = str(raw.get("sender_app_mnemonic") or "ifarm-datashare")
    timeout_seconds = int(raw.get("timeout_seconds") or fallback_timeout)
    retry_attempts = int(raw.get("retry_attempts") or fallback_retries)
    bearer_token = str(raw.get("bearer_token") or fallback_bearer_token or "").strip() or None
    form_mapping = raw.get("form_mapping") or {}
    auth = raw.get("auth") or {}
    return RegistryIntakeConfig(
        enabled=enabled,
        base_url=base_url,
        sender_app_mnemonic=sender,
        timeout_seconds=timeout_seconds,
        retry_attempts=retry_attempts,
        bearer_token=bearer_token,
        form_mapping=form_mapping,
        farmer_lookup=bool(raw.get("farmer_lookup", False)),
        missing_farmer_id=_choice(raw.get("missing_farmer_id"), ("hold", "draft"), "missing_farmer_id"),
        finalize=bool(raw.get("finalize", True)),
        value_maps=_value_maps(raw.get("value_maps")),
        token_url=str(auth.get("token_url") or "").strip() or None,
        client_id=str(auth.get("client_id") or "").strip() or None,
        client_secret=os.environ.get(CLIENT_SECRET_ENV, "").strip() or None,
        kebele_codes=str(raw.get("kebele_codes") or "").strip() or None,
    )


def build_section_payloads(event: DatashareEvent) -> list[tuple[str, list[dict[str, Any]]]]:
    details_key = DETAILS_BY_SHARE_ID.get(event.share_id)
    season_key = SEASON_BY_SHARE_ID.get(event.share_id)
    if not details_key or not season_key:
        raise ValueError(f"unsupported share_id for intake mapping: {event.share_id}")

    record = event.record
    ordered = [
        ("crop_farmer_lookup", _normalize_lookup_rows(_as_rows(record.get("crop_farmer_lookup")))),
        (season_key, _as_rows(record.get(season_key))),
        (details_key, _as_rows(record.get(details_key))),
    ]
    ordered += [
        (key, [_fit_season(event, row) for row in _as_rows(record.get(key)) if _says_something(key, row)])
        for key in OPTIONAL_SECTIONS_BY_SHARE_ID.get(event.share_id, ())
    ]
    return [(name, rows) for name, rows in ordered if rows]


def _says_something(section_name: str, row: dict[str, Any]) -> bool:
    """False for a cluster row without a cluster, or an infestation row without an infestation."""
    if section_name == "cs_infestation_details":
        return any(
            _filled(value) and value != [] for name, value in row.items()
            if name not in INFESTATION_CONTEXT_FIELDS
        )
    return _filled(row.get("cluster_name"))


def _fit_season(event: DatashareEvent, row: dict[str, Any]) -> dict[str, Any]:
    """Drop a formation date outside the season: the registry refuses the intake."""
    formed, start, end = (_as_date(row.get(k)) for k in ("establishing_date", "start_gc", "end_gc"))
    if formed is None or (start is None or formed >= start) and (end is None or formed <= end):
        # Unreadable dates are sent as received: the registry says what is wrong with them.
        return row
    logger.warning("establishing_date outside the season, not sent event_id=%s", event.event_id)
    return {name: value for name, value in row.items() if name != "establishing_date"}


def _as_date(value: Any) -> date | None:
    """An ISO date or date-time as a date; None when empty or not ISO."""
    text = str(value or "").strip()
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date() if text else None
    except ValueError:
        return None


def emptied_sections(
    event: DatashareEvent, filled_before: frozenset[str]
) -> list[tuple[str, list[dict[str, Any]]]]:
    """Sections we filled earlier that now say nothing; never ones only staff filled."""
    sent = {name for name, _ in build_section_payloads(event)}
    return [
        (key, [])
        for key in OPTIONAL_SECTIONS_BY_SHARE_ID.get(event.share_id, ())
        if key in filled_before and key in event.record and key not in sent
    ]


def prepare_section_rows(
    section_name: str,
    rows: list[dict[str, Any]],
    *,
    root_id: str,
) -> list[dict[str, Any]]:
    """Attach internal_record_id / link_internal_record_id the way Crop Sown seed does."""
    prepared: list[dict[str, Any]] = []
    seen: dict[str, int] = {}
    for index, row in enumerate(rows):
        out = {name: _exact_number(value) for name, value in row.items()}
        if section_name in ROOT_SECTION_KEYS:
            out["internal_record_id"] = out.get("internal_record_id") or root_id
        else:
            # Keyed on the plot, so a later version updates the same row even if rows move.
            land = str(row.get("land_id") or "").strip()
            key = f"land:{land}#{seen.get(land, 0)}" if land else str(index)
            seen[land] = seen.get(land, 0) + 1
            out["internal_record_id"] = out.get("internal_record_id") or str(
                uuid.uuid5(uuid.NAMESPACE_URL, f"{root_id}/{section_name}/{key}")
            )
            out["link_internal_record_id"] = out.get("link_internal_record_id") or root_id
        prepared.append(out)
    return prepared


@dataclass(frozen=True)
class SubmitResult:
    submission_id: str
    root_id: str
    finalized: bool
    sent: dict[str, list[dict[str, Any]]]


class RegistryApiError(RuntimeError):
    """The registry answered with an error envelope."""

    def __init__(self, path: str, status: int, code: str | None, message: str | None) -> None:
        super().__init__(f"{path} failed status={status} code={code} message={message}")
        self.path, self.status, self.code, self.message = path, status, code, message


class RegistryUnavailable(RuntimeError):
    """The registry could not be reached, refused the credentials or lacks the route."""


PAYLOAD_REFUSED_STATUSES = frozenset({400, 422})
TRANSIENT_STATUSES = frozenset({408, 409, 425, 429, 500, 502, 503, 504})


class RegistryIntakeSubmitter:
    def __init__(self, config: RegistryIntakeConfig) -> None:
        self.config = config
        self.tokens = TokenProvider(
            static_token=config.bearer_token,
            token_url=config.token_url,
            client_id=config.client_id,
            client_secret=config.client_secret,
            timeout_seconds=config.timeout_seconds,
        )

    def submit_event(
        self,
        event: DatashareEvent,
        *,
        include_farmer: bool = True,
        finalize: bool = True,
        submission_id: str | None = None,
        root_id: str | None = None,
        only_sections: frozenset[str] | None = None,
        on_created: Callable[[str, str], None] | None = None,
        filled_before: frozenset[str] = frozenset(),
    ) -> SubmitResult:
        """Save the event's sections as one intake submission, then finalize it."""
        if not self.config.enabled:
            raise RegistryUnavailable("registry intake submitter is disabled")
        if not self.config.base_url:
            raise RegistryUnavailable("registry intake base_url is not configured")
        if not self.tokens.configured:
            raise RegistryUnavailable(
                "no registry token: set registry_api.auth (client credentials) or IFARM_DIRECT_BEARER_TOKEN"
            )

        stage_map = self.config.form_mapping.get(event.share_id) or {}
        form_id = str(stage_map.get("form_id") or "")
        register_id = str(stage_map.get("register_id") or "")
        sections_map = stage_map.get("sections") or {}
        if not form_id or not register_id or not sections_map:
            raise RuntimeError(f"form mapping is incomplete for share_id={event.share_id}")

        root_id = root_id or str(uuid.uuid4())
        sent: dict[str, list[dict[str, Any]]] = {}
        sections = build_section_payloads(event)
        if submission_id and only_sections is None:
            sections += emptied_sections(event, filled_before)
        for section_name, rows in sections:
            if section_name == "crop_farmer_lookup" and not include_farmer:
                continue
            if only_sections is not None and section_name not in only_sections:
                continue
            section_cfg = sections_map.get(section_name) or {}
            if not section_cfg and section_name in OPTIONAL_SECTIONS_BY_SHARE_ID.get(event.share_id, ()):
                logger.warning(
                    "section not in form_mapping, not sent event_id=%s section=%s",
                    event.event_id, section_name,
                )
                continue
            section_id = str(section_cfg.get("section_id") or "")
            section_register_id = str(section_cfg.get("section_register_id") or "")
            if not section_id or not section_register_id:
                raise RuntimeError(
                    f"missing section mapping for share_id={event.share_id} section={section_name}"
                )
            prepared = prepare_section_rows(section_name, rows, root_id=root_id)
            payload = {
                "submission_id": submission_id,
                "section_id": section_id,
                "section_payload": prepared,
                "section_register_id": section_register_id,
                "form_id": form_id,
                "register_id": register_id,
                "created_by": "ifarm-datashare",
                "documents": [],
            }
            reply_payload = self._post(
                "/intake-form-data/save_intake_form_submission",
                payload,
                once=submission_id is None,
            )
            sent[section_name] = prepared
            if not submission_id:
                submission_id = str(reply_payload.get("submission_id") or "")
                if not submission_id:
                    raise RuntimeError(
                        f"save_intake_form_submission returned no submission_id for share_id={event.share_id}"
                    )
                if on_created:
                    on_created(submission_id, root_id)

        if not submission_id:
            raise RuntimeError(f"no mappable rows to submit for share_id={event.share_id}")

        if finalize:
            self._post(
                "/intake-form-data/finalize_intake_form_submission",
                {
                    "submission_id": submission_id,
                    "register_id": register_id,
                    "form_id": form_id,
                },
                once=True,
            )
        return SubmitResult(submission_id=submission_id, root_id=root_id, finalized=finalize, sent=sent)

    def read_submission(self, submission_id: str) -> dict[str, Any]:
        """The submission as the registry stored it (every section and its records)."""
        return self._post(
            "/intake-form-data/get_intake_form_submission",
            {"submission_id": submission_id},
            once=False,
        )

    def draft_status(self, submission_id: str) -> str | None:
        """"DRAFT", "FINAL", ... or None when the registry no longer has the submission."""
        try:
            status = self.read_submission(submission_id).get("draft_status")
        except RegistryApiError as exc:
            if exc.code == NOT_FOUND_SUBMISSION_CODE:
                return None
            raise
        return str(status or "").upper()

    def delete_submission(self, submission_id: str) -> None:
        """Remove an intake. The registry does not check its state, so the caller must."""
        self._post(
            "/intake-form-data/delete_intake_form_submission",
            {"submission_id": submission_id},
            once=True,
        )

    def fill_farmer_ids(self, event: DatashareEvent) -> tuple[DatashareEvent, str | None]:
        """The event with each missing Farmer ID filled from its Fayda ID, and the issue left."""
        filled: list[dict[str, Any]] = []
        for row in _as_rows(event.record.get("crop_farmer_lookup")):
            out = dict(row)
            if not _filled(out.get("farmer_id")):
                fan, fin = _fayda_pair(out)
                if not (fan or fin):
                    return event, "fayda_id_missing"
                farmer_id, issue = self._resolve_farmer_id(event, fan, fin)
                if issue:
                    return event, issue
                out["farmer_id"] = farmer_id
            filled.append(out)
        updated = replace(event, record={**event.record, "crop_farmer_lookup": filled})
        return updated, farmer_identity_issue(updated)

    def _resolve_farmer_id(
        self, event: DatashareEvent, fan: str | None, fin: str | None
    ) -> tuple[str | None, str | None]:
        try:
            reply = self._post(
                RESOLVE_PATH, {"fayda_fan_id": fan, "fayda_fin": fin}, once=False
            )
        except RegistryApiError as exc:
            code = exc.code or ""
            if code in NOT_FOUND_CODES:
                issue = "farmer_not_found"
            elif code.startswith("FARMER_REFERENCE_"):
                issue = "farmer_lookup_failed"
            else:
                issue = "fayda_id_invalid"
            logger.warning(
                "farmer lookup refused event_id=%s issue=%s code=%s",
                event.event_id, issue, code,
            )
            return None, issue
        farmer_id = reply.get("farmer_id")
        if not _filled(farmer_id):
            return None, "farmer_lookup_failed"
        logger.info("farmer id resolved from fayda id event_id=%s", event.event_id)
        return str(farmer_id), None

    def _post(self, path: str, payload: dict[str, Any], *, once: bool) -> dict[str, Any]:
        """POST one envelope; the reply's response_payload."""
        envelope = {
            "request_header": {
                "sender_app_mnemonic": self.config.sender_app_mnemonic,
                "sender_app_url": "http://ifarm-datashare.local",
                "request_id": str(uuid.uuid4()),
                "request_timestamp": datetime.now(timezone.utc).isoformat(),
            },
            "request_body": {
                "request_payload": payload,
                "pagination_request": {"current_page": 1, "page_size": 100},
            },
        }
        body = json.dumps(envelope).encode("utf-8")
        attempts = 1 if once else max(1, self.config.retry_attempts)
        renewed = False
        attempt = 0
        while True:
            attempt += 1
            try:
                token = self.tokens.token()
            except TokenError as exc:
                raise RegistryUnavailable(f"{path}: {exc}") from exc
            csrf = uuid.uuid4().hex
            req = request.Request(
                f"{self.config.base_url}{path}",
                data=body,
                method="POST",
                headers={
                    "Authorization": f"Bearer {token}",
                    "X-CSRF-Token": csrf,
                    "Cookie": f"X-CSRF-Token={csrf}",
                    "Content-Type": "application/json",
                },
            )
            try:
                with request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
                    status = int(resp.status)
                    parsed = json.loads(resp.read() or b"{}")
            except error.HTTPError as exc:
                if exc.code == 401 and self.tokens.renewable and not renewed:
                    renewed = True
                    attempt -= 1
                    try:
                        self.tokens.token(force=True)
                    except TokenError as token_exc:
                        raise RegistryUnavailable(f"{path}: {token_exc}") from token_exc
                    continue
                if exc.code in PAYLOAD_REFUSED_STATUSES:
                    raise RegistryApiError(path, exc.code, f"HTTP_{exc.code}", _error_text(exc)) from exc
                if exc.code in TRANSIENT_STATUSES and attempt < attempts:
                    time.sleep(min(2.0 * attempt, 5.0))
                    continue
                raise RegistryUnavailable(f"{path} HTTP {exc.code}") from exc
            except (error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as exc:
                if attempt < attempts:
                    time.sleep(min(2.0 * attempt, 5.0))
                    continue
                raise RegistryUnavailable(f"{path} unreachable: {exc}") from exc
            header = parsed.get("response_header") or {}
            if status != 200 or header.get("response_status") != "SUCCESS":
                raise RegistryApiError(
                    path,
                    status,
                    header.get("response_error_code"),
                    header.get("response_error_message"),
                )
            return (parsed.get("response_body") or {}).get("response_payload") or {}


def _error_text(exc: error.HTTPError) -> str:
    try:
        return exc.read().decode("utf-8", "replace")[:500]
    except Exception:
        return str(exc)


def _normalize_lookup_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Map iFarm Fayda aliases onto Crop Sown lookup field ``fayda_id``."""
    normalized: list[dict[str, Any]] = []
    for row in rows:
        out = dict(row)
        if not out.get("fayda_id"):
            for alias in ("fayda_fan_id", "fayda_fin"):
                value = out.get(alias)
                if value:
                    out["fayda_id"] = value
                    break
        normalized.append(out)
    return normalized


def _as_rows(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("section payload must be a list")
    rows: list[dict[str, Any]] = []
    for row in value:
        if not isinstance(row, dict):
            raise ValueError("section row must be an object")
        rows.append(row)
    return rows
