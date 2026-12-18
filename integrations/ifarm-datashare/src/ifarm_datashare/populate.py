from __future__ import annotations

import json
import logging
from dataclasses import dataclass, replace
from pathlib import Path
from urllib import error, request

from .models import DatashareEvent
from .audit import Auditor
from .locations import KebeleCodes
from .partner_api import PartnerApi
from .records import RecordLedger, RecordState
from .registry_intake import (
    OPTIONAL_SECTIONS_BY_SHARE_ID,
    RegistryApiError,
    RegistryIntakeSubmitter,
    RegistryUnavailable,
    SubmitResult,
    build_section_payloads,
    farmer_identity_issue,
)
from .values import Translation, apply_value_maps, fill_production_season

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
        partner_api: PartnerApi | None = None,
        drafts_directory: Path | None = None,
        auditor: Auditor | None = None,
        records_directory: Path | None = None,
        review_directory: Path | None = None,
    ) -> None:
        self.approval_directory = approval_directory
        self.direct_directory = direct_directory
        self.direct_target_url = direct_target_url
        self.direct_timeout_seconds = direct_timeout_seconds
        self.direct_bearer_token = direct_bearer_token
        self.direct_retry_attempts = direct_retry_attempts
        self.registry_submitter = registry_submitter
        self.partner_api = partner_api
        sender = partner_api or registry_submitter
        table = sender.config.kebele_codes if sender else None
        self.kebele_codes = KebeleCodes.load(table) if table else None
        self.drafts_directory = drafts_directory or direct_directory.parent / "drafts"
        self.auditor = auditor
        self.ledger = RecordLedger(records_directory or direct_directory.parent / "records")
        self.review_directory = review_directory or direct_directory.parent / "review"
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
        if self.partner_api is not None:
            return self._send_once(event, applied, held, draft)
        submitter = self.registry_submitter
        translations: list[Translation] = []
        known = self.ledger.load(event) if submitter is not None else None
        if known is not None and known.supersedes(event):
            return self._skip_superseded(event, known, held, draft)
        review = self._path_for(self.review_directory, event)
        if review.is_file():
            return PopulateResult(event_id=event.event_id, mode="review", path=review, created=False)
        if known is not None and known.state in ("sending", "sent"):
            return self._set_for_review(event, event, known, "sent_through_partner_api", held, translations)
        if submitter is not None and event.moment == "deleted":
            return self._delete(event, known, applied, held, draft)

        if submitter is not None:
            event, translations = self._translate(event, submitter.config.value_maps)

        issue = farmer_identity_issue(event)

        note = _read_json(draft)
        if note is not None:
            return self._complete_draft(received, event, note, draft, applied, issue, translations)

        # The intake an earlier version of this activity created, if any.
        existing = known if known is not None and known.submission_id else None
        if existing is not None:
            status = "FINAL" if existing.state == "final" else submitter.draft_status(existing.submission_id)
            if status != "DRAFT":
                reason = "intake_removed_in_registry" if status is None else "finalized_intake_changed"
                return self._set_for_review(received, event, existing, reason, held, translations)

        if issue:
            if submitter is not None and submitter.config.missing_farmer_id == "draft":
                submitted = self._submit(
                    received, event, translations,
                    include_farmer=False, finalize=False, **_target(existing),
                )
                return self._write_draft_note(
                    received, event, issue, submitted, draft, held, translations, existing
                )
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
        if submitter is not None:
            submitted = self._submit(
                received, event, translations,
                finalize=submitter.config.finalize, **_target(existing),
            )
            if not submitted.finalized:
                return self._write_draft_note(
                    received, event, "finalize_disabled", submitted, draft, held, translations, existing
                )
            self._remember_final(event, submitted, existing)
            payload["submission_id"] = submitted.submission_id
            self._audit(received, event, "applied", None, translations, submitted)
        elif self.direct_target_url:
            self._post_direct_payload(payload)
        _write_json(applied, payload)
        _remove_if_held(held)
        return PopulateResult(
            event_id=event.event_id, mode="direct", path=applied, created=True
        )

    def _translate(self, event, value_maps) -> tuple[DatashareEvent, list[Translation]]:
        event, translations = apply_value_maps(fill_production_season(event), value_maps)
        if self.kebele_codes is not None:
            event, moved = self.kebele_codes.translate(event)
            translations = translations + moved
        return event, translations

    def _send_once(self, event, applied: Path, held: Path, draft: Path) -> PopulateResult:
        """Partner API: keep the newest version until the activity is complete, then send it once.

        The registry cannot update or delete what it received, so what follows goes to a person.
        """
        review = self._path_for(self.review_directory, event)
        if review.is_file():
            return PopulateResult(event_id=event.event_id, mode="review", path=review, created=False)
        if not event.record_id:
            return self._set_for_review(event, event, None, "no_record_id", held, [])
        known = self.ledger.load(event)
        if known is not None and known.supersedes(event):
            return self._skip_superseded(event, known, held, draft)
        if known is not None and (
            known.state in ("sent", "draft", "final")
            or known.state == "sending" and known.event_id != event.event_id
        ):
            change = "deleted" if event.moment == "deleted" else "changed"
            return self._set_for_review(event, event, known, f"{change}_after_sending", held, [])
        if event.moment == "deleted":
            self._drop_older_held(event, known)
            return self._delete(event, known, applied, held, draft)

        completed = self.partner_api.is_complete(event) or bool(known and known.completed)
        waiting = RecordState(event.record_version, event.event_id, "held", completed=completed)
        reason = farmer_identity_issue(event) if completed else "not_complete"
        if reason:
            payload = self._payload_for(event, "held")
            payload["hold_reason"] = reason
            result = self._write_once(held, event, payload)
            self.ledger.save(event, waiting)
            self._drop_older_held(event, known)
            if result.created:
                logger.info("held share_id=%s event_id=%s reason=%s", event.share_id, event.event_id, reason)
                self._audit(event, event, "held", reason, [])
            return result

        translated, translations = self._translate(event, self.partner_api.config.value_maps)
        # Noted before sending: after a lost reply only this same event may be sent again.
        self.ledger.save(event, replace(waiting, state="sending"))
        try:
            tracking_id = self.partner_api.send(translated)
        except RegistryUnavailable:
            raise
        except Exception as exc:
            self.ledger.save(event, waiting)
            self._audit(event, translated, "refused", str(exc), translations)
            raise
        self.ledger.save(event, replace(waiting, state="sent", tracking_id=tracking_id))
        payload = self._payload_for(translated, "direct")
        payload["tracking_id"] = tracking_id
        _write_json(applied, payload)
        _remove_if_held(held)
        self._drop_older_held(event, known)
        logger.info("sent share_id=%s event_id=%s tracking_id=%s", event.share_id, event.event_id, tracking_id)
        self._audit(event, translated, "sent", None, translations)
        return PopulateResult(event_id=event.event_id, mode="direct", path=applied, created=True)

    def _drop_older_held(self, event, known: RecordState | None) -> None:
        if known is not None and known.event_id != event.event_id:
            name = Path(_safe_name(event.share_id)) / f"{_safe_name(known.event_id)}.json"
            _remove_if_held(self.approval_directory / name)

    def adopt_earlier_intakes(self, load_event) -> int:
        """Record intakes made before the ledger existed, so a later change updates them."""
        if self.registry_submitter is None and self.partner_api is None:
            return 0
        adopted = 0
        for directory, state in ((self.drafts_directory, "draft"), (self.direct_directory, "final")):
            for path in sorted(directory.glob("*/*.json")):
                note = _read_json(path)
                message = load_event(str(note.get("event_id"))) if note and note.get("submission_id") else None
                if message is None:
                    continue
                event = DatashareEvent.from_dict(message)
                known = self.ledger.load(event)
                if not event.record_id or known is not None and (
                    known.record_version or 0) >= (event.record_version or 0):
                    continue
                sent = {name for name, _ in build_section_payloads(event)}
                self.ledger.save(event, RecordState(
                    event.record_version, event.event_id, state,
                    str(note["submission_id"]), note.get("root_id"),
                    bool(note.get("farmer_included", state == "final")),
                    sorted(sent & set(OPTIONAL_SECTIONS_BY_SHARE_ID.get(event.share_id, ()))),
                ))
                adopted += 1
        if adopted:
            logger.info("adopted %s intakes made before the record ledger", adopted)
        return adopted

    def _submit(self, received, event, translations, **kwargs) -> SubmitResult:
        if event.record_id and "submission_id" not in kwargs:
            # Remember it at once, so a later refusal cannot lead to a second intake.
            kwargs["on_created"] = lambda submission_id, root_id: self.ledger.save(
                event, RecordState(event.record_version, event.event_id, "draft", submission_id, root_id)
            )
        try:
            return self.registry_submitter.submit_event(event, **kwargs)
        except RegistryApiError as exc:
            self._audit(received, event, "refused", str(exc), translations)
            raise

    def _skip_superseded(self, event, known: RecordState, held: Path, draft: Path) -> PopulateResult:
        _remove_if_held(held)
        draft.unlink(missing_ok=True)
        logger.info(
            "superseded share_id=%s event_id=%s record_version=%s applied_version=%s",
            event.share_id, event.event_id, event.record_version, known.record_version,
        )
        return PopulateResult(event_id=event.event_id, mode="superseded", path=held, created=False)

    def _delete(self, event, known: RecordState | None, applied: Path, held: Path, draft: Path):
        """Delete the activity's draft intake. A finalized one is left for a person."""
        if not event.record_id:
            return self._set_for_review(event, event, None, "deleted_without_record_id", held, [])
        removed = None
        if known is not None and known.submission_id:
            submitter = self.registry_submitter
            status = "FINAL" if known.state == "final" else submitter.draft_status(known.submission_id)
            if status not in ("DRAFT", None):
                return self._set_for_review(event, event, known, "finalized_intake_deleted", held, [])
            if status == "DRAFT":
                submitter.delete_submission(known.submission_id)
                removed = known.submission_id
        self.ledger.save(event, RecordState(event.record_version, event.event_id, "deleted"))
        if known is not None:
            self._drop_notes(event, known.event_id)
        _remove_if_held(held)
        draft.unlink(missing_ok=True)
        payload = self._payload_for(event, "direct")
        payload["deleted_submission_id"] = removed
        _write_json(applied, payload)
        logger.info(
            "deleted share_id=%s event_id=%s removed_submission_id=%s",
            event.share_id, event.event_id, removed,
        )
        self._audit(event, event, "deleted", None if removed else "no draft to remove", [])
        return PopulateResult(event_id=event.event_id, mode="deleted", path=applied, created=True)

    def _set_for_review(self, received, event, known: RecordState | None, reason, held, translations):
        target = self._path_for(self.review_directory, event)
        payload = self._payload_for(event, "review")
        payload["review_reason"] = reason
        payload["submission_id"] = known.submission_id if known else None
        if known is not None and known.tracking_id:
            payload["tracking_id"] = known.tracking_id
        _write_json(target, payload)
        _remove_if_held(held)
        if known is not None:
            state = "final" if reason.startswith("finalized") else known.state
            self.ledger.save(
                event, replace(known, record_version=event.record_version, event_id=event.event_id, state=state)
            )
            self._drop_notes(event, known.event_id)
        logger.warning(
            "needs review share_id=%s event_id=%s reason=%s path=%s",
            event.share_id, event.event_id, reason, target,
        )
        self._audit(received, event, "review", reason, translations)
        return PopulateResult(event_id=event.event_id, mode="review", path=target, created=True)

    def _drop_notes(self, event, event_id: str) -> None:
        """An older version's draft note must not be completed any more."""
        name = Path(_safe_name(event.share_id)) / f"{_safe_name(event_id)}.json"
        (self.drafts_directory / name).unlink(missing_ok=True)

    def _remember_final(self, event, submitted: SubmitResult, existing: RecordState | None) -> None:
        farmer = "crop_farmer_lookup" in submitted.sent or bool(existing and existing.farmer_included)
        self.ledger.save(event, RecordState(
            event.record_version, event.event_id, "final",
            submitted.submission_id, submitted.root_id, farmer,
            _filled_sections(event, submitted, existing),
        ))
        if existing is not None and existing.event_id != event.event_id:
            self._drop_notes(event, existing.event_id)

    def _write_draft_note(self, received, event, reason, submitted, draft, held, translations, existing=None):
        farmer_included = "crop_farmer_lookup" in submitted.sent or bool(existing and existing.farmer_included)
        payload = self._payload_for(event, "draft")
        payload.update(
            draft_reason=reason,
            submission_id=submitted.submission_id,
            root_id=submitted.root_id,
            farmer_included=farmer_included,
        )
        _write_json(draft, payload)
        _remove_if_held(held)
        self.ledger.save(event, RecordState(
            event.record_version, event.event_id, "draft",
            submitted.submission_id, submitted.root_id, farmer_included,
            _filled_sections(event, submitted, existing),
        ))
        if existing is not None and existing.event_id != event.event_id:
            self._drop_notes(event, existing.event_id)
        logger.warning(
            "draft share_id=%s event_id=%s reason=%s submission_id=%s path=%s",
            event.share_id, event.event_id, reason, submitted.submission_id, draft,
        )
        self._audit(received, event, "draft", reason, translations, submitted)
        return PopulateResult(event_id=event.event_id, mode="draft", path=draft, created=True)

    def _complete_draft(self, received, event, note, draft, applied, issue, translations):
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
        self.ledger.save(event, RecordState(
            event.record_version, event.event_id, "final",
            submitted.submission_id, submitted.root_id, True,
            _filled_sections(event, submitted, self.ledger.load(event)),
        ))
        payload = self._payload_for(event, "direct")
        payload["submission_id"] = submitted.submission_id
        payload["completed_from_draft"] = note.get("draft_reason")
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


def _target(existing: RecordState | None) -> dict[str, str]:
    """submit_event arguments that make it update an existing intake."""
    if existing is None:
        return {}
    return {
        "submission_id": existing.submission_id,
        "root_id": existing.root_id,
        "filled_before": frozenset(existing.optional_sections),
    }


def _filled_sections(event, submitted: SubmitResult, existing: RecordState | None) -> list[str]:
    """Optional sections of the intake that hold rows we sent."""
    before = set(existing.optional_sections) if existing else set()
    return sorted(
        key for key in OPTIONAL_SECTIONS_BY_SHARE_ID.get(event.share_id, ())
        if (submitted.sent[key] if key in submitted.sent else key in before)
    )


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
