import json
from dataclasses import replace
from pathlib import Path

import pytest

from ifarm_datashare.consumer import process_payload
from ifarm_datashare.models import DatashareEvent
from ifarm_datashare.populate import EventPopulator
from ifarm_datashare.registry_intake import (
    RESOLVE_PATH,
    RegistryApiError,
    RegistryUnavailable,
    SubmitResult,
    RegistryIntakeSubmitter,
    farmer_identity_issue,
    parse_registry_intake_config,
)
from ifarm_datashare.store import EventStore


def _payload(lookup_rows, event_id="evt-1"):
    return {
        "schema": "ifarm.datashare.farm-management.v1",
        "share_id": "harvesting",
        "moment": "planned",
        "event_id": event_id,
        "record_code": "ACT-1",
        "record": {
            "crop_farmer_lookup": lookup_rows,
            "cs_common_intake_season": [{"crop_year": "2026"}],
            "cs_harvest_details": [{"land_id": "PLT-1"}],
        },
    }


COMPLETE = [{"farmer_id": "FR-000000000001", "fayda_fan_id": "1234567890123456"}]


FAN = "1234568948465649"
RESOLVED = "FR-000000000042"


def _config(farmer_lookup=False):
    return parse_registry_intake_config(
        {"enabled": True, "base_url": "http://registry.invalid", "bearer_token": "t",
         "farmer_lookup": farmer_lookup},
        fallback_timeout=1, fallback_retries=1, fallback_bearer_token=None,
    )


class FakeSubmitter(RegistryIntakeSubmitter):
    """The real submitter with the HTTP call replaced."""

    def __init__(self, fail_times=0, farmer_lookup=False, resolve_reply=None):
        super().__init__(_config(farmer_lookup))
        self.calls = 0
        self.fail_times = fail_times
        self.resolve_reply = resolve_reply or {"farmer_id": RESOLVED}
        self.posts = []
        self.submitted = []

    def submit_event(self, event, *, include_farmer=True, finalize=True, submission_id=None,
                     root_id=None, only_sections=None):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("registry down")
        self.submitted.append(event)
        self.last_kwargs = {"include_farmer": include_farmer, "finalize": finalize,
                            "submission_id": submission_id, "only_sections": only_sections}
        sent = {k: v for k, v in event.record.items()
                if include_farmer or k != "crop_farmer_lookup"}
        if only_sections is not None:
            sent = {k: v for k, v in sent.items() if k in only_sections}
        return SubmitResult(submission_id or f"sub-{self.calls}", root_id or "root-1", finalize, sent)

    def _post(self, path, payload, *, once):
        self.posts.append((path, payload))
        if isinstance(self.resolve_reply, Exception):
            raise self.resolve_reply
        return self.resolve_reply


def _populator(tmp_path: Path, submitter) -> EventPopulator:
    return EventPopulator(
        approval_directory=tmp_path / "approval_queue",
        direct_directory=tmp_path / "direct_applied",
        registry_submitter=submitter,
    )


@pytest.mark.parametrize(
    "rows, issue",
    [
        (COMPLETE, None),
        ([{"farmer_id": "FR-000000000001", "fayda_fin": "123456789012"}], None),
        ([{"farmer_id": None, "fayda_fan_id": "1234567890123456"}], "farmer_id_missing"),
        ([{"farmer_id": "  ", "fayda_fan_id": "1234567890123456"}], "farmer_id_missing"),
        ([{"farmer_id": "FR-000000000001", "fayda_fan_id": None}], "fayda_id_missing"),
        ([], "farmer_lookup_missing"),
        (None, "farmer_lookup_missing"),
    ],
)
def test_farmer_identity_issue(rows, issue):
    assert farmer_identity_issue(DatashareEvent.from_dict(_payload(rows))) == issue


def test_missing_farmer_id_is_held_not_submitted(tmp_path: Path):
    submitter = FakeSubmitter()
    populator = _populator(tmp_path, submitter)
    event = DatashareEvent.from_dict(
        _payload([{"farmer_id": None, "fayda_fan_id": "1234568948465649"}])
    )

    result = populator.populate(event, require_approval=False)

    assert result.mode == "held" and result.created
    assert submitter.calls == 0
    assert result.path == tmp_path / "approval_queue" / "harvesting" / "evt-1.json"
    held = json.loads(result.path.read_text(encoding="utf-8"))
    assert held["hold_reason"] == "farmer_id_missing"
    assert not (tmp_path / "direct_applied" / "harvesting" / "evt-1.json").exists()
    assert populator.populate(event, require_approval=False).created is False


def test_applied_file_written_only_after_successful_submit(tmp_path: Path):
    submitter = FakeSubmitter()
    result = _populator(tmp_path, submitter).populate(
        DatashareEvent.from_dict(_payload(COMPLETE)), require_approval=False
    )

    assert result.mode == "direct" and result.created
    assert json.loads(result.path.read_text(encoding="utf-8"))["submission_id"] == "sub-1"


def test_failed_submit_is_retried_on_redelivery(tmp_path: Path):
    store = EventStore(tmp_path / "events")
    submitter = FakeSubmitter(fail_times=1)
    populator = _populator(tmp_path, submitter)
    payload = _payload(COMPLETE)

    with pytest.raises(RuntimeError):
        process_payload(store, payload, populator=populator, require_approval=False)
    assert not (tmp_path / "direct_applied" / "harvesting" / "evt-1.json").exists()

    assert process_payload(store, payload, populator=populator, require_approval=False) is False
    assert submitter.calls == 2
    assert (tmp_path / "direct_applied" / "harvesting" / "evt-1.json").is_file()

    process_payload(store, payload, populator=populator, require_approval=False)
    assert submitter.calls == 2


def _missing(fayda=None):
    return DatashareEvent.from_dict(
        _payload([{"farmer_id": None, **(fayda or {"fayda_fan_id": FAN})}])
    )


def test_lookup_disabled_by_default_holds_without_calling_registry(tmp_path: Path):
    submitter = FakeSubmitter()
    result = _populator(tmp_path, submitter).populate(_missing(), require_approval=False)
    assert result.mode == "held"
    assert submitter.posts == []


def test_lookup_fills_farmer_id_then_submits(tmp_path: Path):
    submitter = FakeSubmitter(farmer_lookup=True)
    result = _populator(tmp_path, submitter).populate(_missing(), require_approval=False)

    assert result.mode == "direct" and result.created
    assert submitter.posts == [(RESOLVE_PATH, {"fayda_fan_id": FAN, "fayda_fin": None})]
    submitted = submitter.submitted[0].record["crop_farmer_lookup"][0]
    assert submitted == {"farmer_id": RESOLVED, "fayda_fan_id": FAN}
    applied = json.loads(result.path.read_text(encoding="utf-8"))
    assert applied["farmer_id_source"] == "fayda_lookup"
    assert applied["record"]["crop_farmer_lookup"][0]["farmer_id"] == RESOLVED


@pytest.mark.parametrize("fayda, sent", [
    ({"fayda_id": "123456789012"}, {"fayda_fan_id": None, "fayda_fin": "123456789012"}),
    ({"fayda_id": "1234 5689 4846 5649"}, {"fayda_fan_id": FAN, "fayda_fin": None}),
    ({"fayda_fin": "123456789012"}, {"fayda_fan_id": None, "fayda_fin": "123456789012"}),
])
def test_lookup_sends_fan_or_fin(fayda, sent):
    submitter = FakeSubmitter(farmer_lookup=True)
    submitter.fill_farmer_ids(_missing(fayda))
    assert submitter.posts == [(RESOLVE_PATH, sent)]


@pytest.mark.parametrize("reply, issue", [
    (RegistryApiError(RESOLVE_PATH, 200, "FARMER_REFERENCE_NOT_FOUND", None), "farmer_not_found"),
    (RegistryApiError(RESOLVE_PATH, 200, "FARMER_REFERENCE_IDENTITY_MISMATCH", None), "farmer_not_found"),
    (RegistryApiError(RESOLVE_PATH, 200, "FARMER_REFERENCE_LOOKUP_UNAVAILABLE", None), "farmer_lookup_failed"),
    (RegistryApiError(RESOLVE_PATH, 200, "Fayda ID: enter the 16-digit FAN or the 12-digit FIN", None),
     "fayda_id_invalid"),
    ({"farmer_id": None}, "farmer_lookup_failed"),
])
def test_lookup_refusal_holds_with_reason(tmp_path: Path, reply, issue):
    submitter = FakeSubmitter(farmer_lookup=True, resolve_reply=reply)
    result = _populator(tmp_path, submitter).populate(_missing(), require_approval=False)

    assert result.mode == "held"
    assert json.loads(result.path.read_text(encoding="utf-8"))["hold_reason"] == issue
    assert submitter.calls == 0


def test_replayed_held_event_is_applied_and_hold_note_removed(tmp_path: Path):
    event = _missing()
    down = FakeSubmitter(
        farmer_lookup=True,
        resolve_reply=RegistryApiError(RESOLVE_PATH, 200, "FARMER_REFERENCE_LOOKUP_UNAVAILABLE", None),
    )
    held = _populator(tmp_path, down).populate(event, require_approval=False).path
    assert held.is_file()

    result = _populator(tmp_path, FakeSubmitter(farmer_lookup=True)).populate(event, require_approval=False)
    assert result.mode == "direct" and result.created
    assert not held.exists()


def test_approval_mode_file_is_never_removed(tmp_path: Path):
    event = DatashareEvent.from_dict(_payload(COMPLETE))
    queued = _populator(tmp_path, FakeSubmitter()).populate(event, require_approval=True).path

    _populator(tmp_path, FakeSubmitter()).populate(event, require_approval=False)
    assert queued.is_file()


def test_registry_unreachable_during_lookup_raises_for_retry(tmp_path: Path):
    submitter = FakeSubmitter(farmer_lookup=True, resolve_reply=RegistryUnavailable("down"))
    with pytest.raises(RegistryUnavailable):
        _populator(tmp_path, submitter).populate(_missing(), require_approval=False)
    assert not any(tmp_path.rglob("*.json"))


def test_a_kebele_table_in_the_config_translates_what_is_sent(tmp_path: Path):
    table = tmp_path / "kebele.csv"
    table.write_text("old_code,kebele,woreda,zone,region,legacy_woreda,legacy_zone,legacy_region\n"
                     "100109888001,100109888001,100109,ET1001,ET10,ET070110,ET0701,ET07\n", encoding="utf-8")
    submitter = FakeSubmitter()
    submitter.config = replace(submitter.config, kebele_codes=str(table))
    payload = _payload(COMPLETE)
    payload["record"]["cs_harvest_details"][0].update(kebele="100109888001", woreda="ET070110")

    _populator(tmp_path, submitter).populate(DatashareEvent.from_dict(payload), require_approval=False)

    row = submitter.submitted[0].record["cs_harvest_details"][0]
    assert (row["kebele"], row["woreda"]) == ("100109888001", "100109")
