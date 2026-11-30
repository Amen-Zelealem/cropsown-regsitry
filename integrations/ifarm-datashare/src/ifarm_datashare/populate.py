from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from urllib import error, request

from .models import DatashareEvent
from .audit import Auditor
from .registry_intake import (
    RegistryApiError,
    RegistryIntakeSubmitter,
    SubmitResult,
    farmer_identity_issue,
)
from .values import Translation, apply_value_maps

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PopulateResult:
    event_id: str
    mode: str
    path: Path
    created: bool


class EventPopulator:
    """Writes one processed event file into approval or direct folder."""

    def __init__(
        self,
        approval_directory: Path,
        direct_directory: Path,
        *,
        direct_target_url: str | None = None,
        direct_timeout_seconds: int = 15,
        direct_bearer_token: str | None = None,
        direct_retry_attempts: int = 3,
        registry_submitter: RegistryIntakeSubmitter | None = None,
        drafts_directory: Path | None = None,
        auditor: Auditor | None = None,
    ) -> None:
        self.approval_directory = approval_directory
        self.direct_directory = direct_directory
        self.direct_target_url = direct_target_url
        self.direct_timeout_seconds = direct_timeout_seconds
        self.direct_bearer_token = direct_bearer_token
        self.direct_retry_attempts = direct_retry_attempts
        self.registry_submitter = registry_submitter
        self.drafts_directory = drafts_directory or direct_directory.parent / "drafts"
        self.auditor = auditor
        self.approval_directory.mkdir(parents=True, exist_ok=True)
        self.direct_directory.mkdir(parents=True, exist_ok=True)

    def populate(self, event: DatashareEvent, require_approval: bool) -> PopulateResult:
        """Queue or apply one event. Safe to call again for an event already handled."""
        if require_approval:
            target = self._path_for(self.approval_directory, event)
            return self._write_once(target, event, self._payload_for(event, "approval"))

        applied = self._path_for(self.direct_directory, event)
        if applied.is_file():
            return PopulateResult(
                event_id=event.event_id, mode="direct", path=applied, created=False
            )

        received = event
        held = self._path_for(self.approval_directory, event)
        draft = self._path_for(self.drafts_directory, event)
        submitter = self.registry_submitter
        translations: list[Translation] = []
        if submitter is not None:
            event, translations = apply_value_maps(event, submitter.config.value_maps)

        issue = farmer_identity_issue(event)
        resolved = False
        if issue == "farmer_id_missing" and self._farmer_lookup_enabled():
            event, issue = submitter.fill_farmer_ids(event)
            resolved = issue is None

        note = _read_json(draft)
        if note is not None:
            return self._complete_draft(received, event, note, draft, applied, issue, resolved, translations)

        if issue:
            if submitter is not None and submitter.config.missing_farmer_id == "draft":
                # Everything but the Farmer lookup goes in now, as a draft.
                submitted = self._submit(
                    received, event, translations, include_farmer=False, finalize=False
                )
                return self._write_draft_note(received, event, issue, submitted, draft, held, translations)
            # The registry would refuse it; park it for a person instead of failing.
            payload = self._payload_for(event, "held")
            payload["hold_reason"] = issue
            result = self._write_once(held, event, payload)
            if result.created:
                logger.warning(
                    "held share_id=%s event_id=%s record_code=%s reason=%s path=%s",
                    event.share_id,
                    event.event_id,
                    event.record_code,
                    issue,
                    held,
                )
                self._audit(received, event, "held", issue, translations)
            return result

        payload = self._payload_for(event, "direct")
        if resolved:
            payload["farmer_id_source"] = "fayda_lookup"
        if submitter is not None:
            submitted = self._submit(received, event, translations, finalize=submitter.config.finalize)
            if not submitted.finalized:
                return self._write_draft_note(
                    received, event, "finalize_disabled", submitted, draft, held, translations
                )
            payload["submission_id"] = submitted.submission_id
            self._audit(received, event, "applied", None, translations, submitted)
        elif self.direct_target_url:
            self._post_direct_payload(payload)
        # Written only after the submit succeeds, so a failed submit is retried
        # when the message is delivered again.
        _write_json(applied, payload)
        # An event held earlier and replayed is no longer waiting.
        _remove_if_held(held)
        return PopulateResult(
            event_id=event.event_id, mode="direct", path=applied, created=True
        )

    def _submit(self, received, event, translations, **kwargs) -> SubmitResult:
        try:
            return self.registry_submitter.submit_event(event, **kwargs)
        except RegistryApiError as exc:
            # Recorded, then raised so the message is set aside.
            self._audit(received, event, "refused", str(exc), translations)
            raise

    def _write_draft_note(self, received, event, reason, submitted, draft, held, translations):
        payload = self._payload_for(event, "draft")
        payload.update(
            draft_reason=reason,
            submission_id=submitted.submission_id,
            root_id=submitted.root_id,
            farmer_included="crop_farmer_lookup" in submitted.sent,
        )
        _write_json(draft, payload)
        _remove_if_held(held)
        logger.warning(
            "draft share_id=%s event_id=%s reason=%s submission_id=%s path=%s",
            event.share_id, event.event_id, reason, submitted.submission_id, draft,
        )
        self._audit(received, event, "draft", reason, translations, submitted)
        return PopulateResult(event_id=event.event_id, mode="draft", path=draft, created=True)

    def _complete_draft(self, received, event, note, draft, applied, issue, resolved, translations):
        """Finish a draft once its Farmer ID is known and finalizing is on."""
        submitter = self.registry_submitter
        farmer_included = bool(note.get("farmer_included"))
        if submitter is None or not submitter.config.finalize or (issue and not farmer_included):
            return PopulateResult(event_id=event.event_id, mode="draft", path=draft, created=False)
        submitted = self._submit(
            received,
            event,
            translations,
            submission_id=str(note["submission_id"]),
            root_id=str(note["root_id"]),
            only_sections=frozenset() if farmer_included else frozenset({"crop_farmer_lookup"}),
            finalize=True,
        )
        payload = self._payload_for(event, "direct")
        payload["submission_id"] = submitted.submission_id
        payload["completed_from_draft"] = note.get("draft_reason")
        if resolved:
            payload["farmer_id_source"] = "fayda_lookup"
        _write_json(applied, payload)
        draft.unlink(missing_ok=True)
        logger.info(
            "draft completed share_id=%s event_id=%s submission_id=%s",
            event.share_id, event.event_id, submitted.submission_id,
        )
        self._audit(received, event, "applied", "completed from draft", translations, submitted)
        return PopulateResult(event_id=event.event_id, mode="direct", path=applied, created=True)

    def _audit(self, received, event, outcome, reason, translations, submitted: SubmitResult | None = None):
        if self.auditor is None:
            return
        self.auditor.record(
            received,
            event,
            outcome=outcome,
            reason=reason,
            translations=translations,
            submission_id=submitted.submission_id if submitted else None,
            sent_rows=submitted.sent if submitted else None,
        )

    def _farmer_lookup_enabled(self) -> bool:
        return self.registry_submitter is not None and self.registry_submitter.config.farmer_lookup

    def _write_once(
        self, target: Path, event: DatashareEvent, payload: dict[str, object]
    ) -> PopulateResult:
        mode = str(payload["mode"])
        if target.is_file():
            return PopulateResult(
                event_id=event.event_id, mode=mode, path=target, created=False
            )
        _write_json(target, payload)
        return PopulateResult(
            event_id=event.event_id, mode=mode, path=target, created=True
        )

    def _path_for(self, base: Path, event: DatashareEvent) -> Path:
        return base / _safe_name(event.share_id) / f"{_safe_name(event.event_id)}.json"

    @staticmethod
    def _payload_for(event: DatashareEvent, mode: str) -> dict[str, object]:
        return {
            "mode": mode,
            "event_id": event.event_id,
            "share_id": event.share_id,
            "moment": event.moment,
            "record_code": event.record_code,
            "record_version": event.record_version,
            "occurred_at": event.occurred_at,
            "record": event.record,
        }

    def _post_direct_payload(self, payload: dict[str, object]) -> None:
        body = json.dumps(payload).encode("utf-8")
        req = request.Request(
            self.direct_target_url or "",
            data=body,
            method="POST",
            headers=_build_headers(self.direct_bearer_token),
        )
        last_error: Exception | None = None
        for attempt in range(1, max(1, self.direct_retry_attempts) + 1):
            try:
                with request.urlopen(req, timeout=self.direct_timeout_seconds) as resp:
                    # Read response to fully complete request and release connection.
                    resp.read()
                    return
            except error.HTTPError as exc:
                if exc.code in {408, 409, 425, 429, 500, 502, 503, 504} and attempt < self.direct_retry_attempts:
                    continue
                raise RuntimeError(
                    f"direct post failed HTTP {exc.code} for {self.direct_target_url}"
                ) from exc
            except error.URLError as exc:
                last_error = exc
                if attempt < self.direct_retry_attempts:
                    continue
        raise RuntimeError(
            f"direct post failed for {self.direct_target_url}: {getattr(last_error, 'reason', last_error)}"
        ) from last_error


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _remove_if_held(path: Path) -> None:
    """Delete a hold note; an approval-mode file at the same path is left alone."""
    try:
        if json.loads(path.read_text(encoding="utf-8")).get("mode") == "held":
            path.unlink()
    except (OSError, ValueError):
        pass


def _write_json(target: Path, payload: dict[str, object]) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _safe_name(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-._" else "_" for ch in value)


def _build_headers(bearer_token: str | None) -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if bearer_token:
        headers["Authorization"] = f"Bearer {bearer_token}"
    return headers
