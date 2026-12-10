"""Updates, deletes and out-of-order versions of one iFarm activity."""
import json
import shutil
from pathlib import Path

import pytest

from ifarm_datashare.locking import StateBusy, exclusive
from ifarm_datashare.models import DatashareEvent
from ifarm_datashare.populate import EventPopulator
from ifarm_datashare.records import RecordLedger
from ifarm_datashare.registry_intake import (
    RegistryApiError,
    RegistryIntakeSubmitter,
    build_section_payloads,
    parse_registry_intake_config,
    prepare_section_rows,
)
from ifarm_datashare.values import fill_production_season

SECTIONS = {
    "crop_farmer_lookup": {"section_id": "lookup", "section_register_id": "r"},
    "cs_common_intake_season": {"section_id": "season", "section_register_id": "r"},
    "cs_sowing_details": {"section_id": "sowing", "section_register_id": "s"},
    "cs_infestation_details": {"section_id": "infestation", "section_register_id": "i"},
}


class Registry(RegistryIntakeSubmitter):
    """The real submitter over an in-memory registry that enforces the draft state."""

    def __init__(self, sections=SECTIONS, **cfg):
        raw = {"enabled": True, "base_url": "http://r", "finalize": False, **cfg,
               "form_mapping": {"sowing": {"form_id": "f", "register_id": "r", "sections": dict(sections)}}}
        super().__init__(parse_registry_intake_config(
            raw, fallback_timeout=1, fallback_retries=1, fallback_bearer_token="t"))
        self.intakes: dict[str, dict] = {}
        self.created = 0
        self.refuse_section = None

    def _post(self, path, payload, *, once):
        action = path.rsplit("/", 1)[-1]
        sid = payload.get("submission_id")
        if action == "save_intake_form_submission":
            if payload["section_id"] == self.refuse_section:
                raise RegistryApiError(path, 200, "REQ-VAL-001", "fill in Season")
            if not sid:
                self.created += 1
                sid = f"sub-{self.created}"
                self.intakes[sid] = {"status": "DRAFT", "sections": {}}
            assert self.intakes[sid]["status"] == "DRAFT", "saved a finalized intake"
            self.intakes[sid]["sections"][payload["section_id"]] = payload["section_payload"]
            return {"submission_id": sid}
        if sid not in self.intakes:
            raise RegistryApiError(path, 200, "REG-ERR-008", "INTAKE_FORM_NOT_FOUND")
        if action == "finalize_intake_form_submission":
            self.intakes[sid]["status"] = "FINAL"
        elif action == "get_intake_form_submission":
            return {"draft_status": self.intakes[sid]["status"]}
        elif action == "delete_intake_form_submission":
            assert self.intakes[sid]["status"] == "DRAFT", "deleted a finalized intake"
            del self.intakes[sid]
        return {}


def _event(version, moment="changed", farmer_id="FR-1", area=1.0, event_id=None, record_id="rec-1"):
    return DatashareEvent.from_dict({
        "schema": "s", "share_id": "sowing", "moment": moment,
        "event_id": event_id or f"e{version}-{moment}",
        "record_id": record_id, "record_version": version,
        "record": {
            "crop_farmer_lookup": [{"farmer_id": farmer_id, "fayda_fan_id": "1234567890123456"}],
            "cs_common_intake_season": [{"crop_year": "2026"}],
            "cs_sowing_details": [{"land_id": "P1", "area_sown": area}],
            "cs_infestation_details": [{"land_id": "P1", "pest_name": "aphid"}],
        },
    })


def _run(tmp_path: Path, registry: Registry, *events):
    populator = EventPopulator(tmp_path / "approval_queue", tmp_path / "direct_applied",
                               registry_submitter=registry)
    return [populator.populate(e, require_approval=False) for e in events]


def _files(tmp_path: Path, folder: str) -> list[str]:
    return sorted(p.stem for p in (tmp_path / folder).glob("*/*.json"))


def test_newer_version_updates_the_same_draft(tmp_path: Path):
    registry = Registry()
    _run(tmp_path, registry, _event(1, "planned", area=1.0))
    first_row = registry.intakes["sub-1"]["sections"]["sowing"][0]["internal_record_id"]
    _run(tmp_path, registry, _event(2, "started", area=2.5))

    assert registry.created == 1
    row = registry.intakes["sub-1"]["sections"]["sowing"][0]
    assert row["area_sown"] == "2.5" and row["internal_record_id"] == first_row
    assert _files(tmp_path, "drafts") == ["e2-started"]


def test_late_older_version_changes_nothing(tmp_path: Path):
    registry = Registry()
    _, late = _run(tmp_path, registry, _event(3, area=3.0), _event(2, area=2.0))
    assert late.mode == "superseded" and registry.created == 1
    assert registry.intakes["sub-1"]["sections"]["sowing"][0]["area_sown"] == "3.0"


def test_delete_removes_the_draft_and_older_events_cannot_bring_it_back(tmp_path: Path):
    registry = Registry()
    _, deleted, late, again = _run(
        tmp_path, registry,
        _event(1, "planned"), _event(4, "deleted"), _event(2, "started"), _event(4, "deleted"))

    assert deleted.mode == "deleted" and late.mode == "superseded" and again.created is False
    assert registry.intakes == {} and registry.created == 1
    assert _files(tmp_path, "drafts") == []


def test_delete_arriving_before_the_creation(tmp_path: Path):
    registry = Registry()
    _run(tmp_path, registry, _event(2, "deleted"), _event(1, "planned"))
    assert registry.created == 0


def test_change_and_delete_of_a_finalized_intake_go_to_review(tmp_path: Path):
    registry = Registry(finalize=True)
    _, changed, deleted = _run(
        tmp_path, registry, _event(1, "planned"), _event(2, area=9.0), _event(3, "deleted"))

    assert changed.mode == "review" and deleted.mode == "review"
    assert registry.created == 1 and registry.intakes["sub-1"]["status"] == "FINAL"
    assert registry.intakes["sub-1"]["sections"]["sowing"][0]["area_sown"] == "1.0"
    assert _files(tmp_path, "review") == ["e2-changed", "e3-deleted"]


def test_draft_finalized_in_the_portal_is_not_touched(tmp_path: Path):
    registry = Registry()
    _run(tmp_path, registry, _event(1, "planned"))
    registry.intakes["sub-1"]["status"] = "FINAL"
    result, = _run(tmp_path, registry, _event(2, "deleted"))
    assert result.mode == "review" and "sub-1" in registry.intakes


def test_draft_removed_in_the_portal_is_not_recreated(tmp_path: Path):
    registry = Registry()
    _run(tmp_path, registry, _event(1, "planned"))
    registry.intakes.clear()
    result, = _run(tmp_path, registry, _event(2))
    assert result.mode == "review" and registry.created == 1
    assert json.loads(result.path.read_text(encoding="utf-8"))["review_reason"] == "intake_removed_in_registry"


def test_update_without_farmer_id_keeps_one_draft(tmp_path: Path):
    registry = Registry(missing_farmer_id="draft")
    _run(tmp_path, registry, _event(1, "planned", farmer_id=None), _event(2, farmer_id=None, area=4.0))
    assert registry.created == 1
    assert "lookup" not in registry.intakes["sub-1"]["sections"]
    assert _files(tmp_path, "drafts") == ["e2-changed"]


def test_activities_do_not_share_intakes(tmp_path: Path):
    registry = Registry()
    _run(tmp_path, registry, _event(1, record_id="a", event_id="x"), _event(1, record_id="b", event_id="y"))
    assert registry.created == 2


def test_infestation_is_sent_only_where_mapped(tmp_path: Path):
    mapped = Registry()
    _run(tmp_path / "a", mapped, _event(1))
    assert "infestation" in mapped.intakes["sub-1"]["sections"]

    without = {k: v for k, v in SECTIONS.items() if k != "cs_infestation_details"}
    unmapped = Registry(sections=without)
    _run(tmp_path / "b", unmapped, _event(1))
    assert "infestation" not in unmapped.intakes["sub-1"]["sections"]


def test_refused_new_intake_is_reused_by_the_next_version(tmp_path: Path):
    registry = Registry()
    registry.refuse_section = "sowing"
    with pytest.raises(RegistryApiError):
        _run(tmp_path, registry, _event(1, "planned"))
    registry.refuse_section = None
    _run(tmp_path, registry, _event(2))
    assert registry.created == 1 and "sowing" in registry.intakes["sub-1"]["sections"]


def _with(event: DatashareEvent, **sections) -> DatashareEvent:
    return DatashareEvent.from_dict({**event.raw, "record": {**event.record, **sections}})


def test_infestation_row_with_only_context_is_not_sent(tmp_path: Path):
    registry = Registry()
    _run(tmp_path, registry, _with(_event(1), cs_infestation_details=[
        {"land_id": "P1", "commodity": "teff", "cluster_name": None, "pest_name": None}]))
    assert "infestation" not in registry.intakes["sub-1"]["sections"]


def test_update_clears_a_section_that_no_longer_says_anything(tmp_path: Path):
    registry = Registry()
    _run(tmp_path, registry, _event(1),
         _with(_event(2), cs_infestation_details=[{"land_id": "P1"}]))
    assert registry.intakes["sub-1"]["sections"]["infestation"] == []


@pytest.mark.parametrize("share, key", [
    ("planning", "cs_cluster_details"), ("cultivation", "cs_cultivation_cluster_details")])
def test_cluster_section_sent_only_when_the_plot_is_in_a_cluster(share, key):
    def names(cluster_name):
        event = DatashareEvent.from_dict({
            "schema": "s", "share_id": share, "moment": "planned", "event_id": "e",
            "record": {key: [{"cluster_name": cluster_name, "season": "Meher"}]}})
        return [name for name, _ in build_section_payloads(event)]

    assert names("FPC one") == [key] and names(None) == []


def test_production_season_taken_from_the_details_when_iFarm_sends_none():
    event = _with(_event(1), cs_sowing_details=[{"season": "Meher"}])
    assert fill_production_season(event).record["cs_common_intake_season"][0]["production_season"] == "Meher"
    given = _with(event, cs_common_intake_season=[{"production_season": "SEASON_BELG"}])
    assert fill_production_season(given) is given


def test_lock_can_be_taken_again_after_release(tmp_path: Path):
    for _ in range(2):
        with exclusive(tmp_path / ".lock"):
            pass


@pytest.mark.parametrize("date, kept", [
    ("2025-01-10", False), ("2026-07-01", True), ("2027-01-01", False),
    ("2026-11-30T18:00:00+03:00", True), ("2026-06-15T00:00:00Z", True),
    ("10/01/2025", True),  # not ISO: sent as received, the registry judges it
])
def test_formation_date_outside_the_season_is_left_out(date, kept):
    event = DatashareEvent.from_dict({
        "schema": "s", "share_id": "planning", "moment": "planned", "event_id": "e",
        "record": {"cs_cluster_details": [{"cluster_name": "FPC", "establishing_date": date,
                                           "start_gc": "2026-06-15", "end_gc": "2026-11-30"}]}})
    (_, rows), = build_section_payloads(event)
    assert ("establishing_date" in rows[0]) is kept


def test_update_leaves_a_section_we_never_filled(tmp_path: Path):
    registry = Registry()
    context_only = [{"land_id": "P1"}]
    _run(tmp_path, registry, _with(_event(1), cs_infestation_details=context_only))
    registry.intakes["sub-1"]["sections"]["infestation"] = [{"pest_name": "entered by staff"}]
    _run(tmp_path, registry, _with(_event(2), cs_infestation_details=context_only))
    assert registry.intakes["sub-1"]["sections"]["infestation"] == [{"pest_name": "entered by staff"}]


def test_state_written_without_section_list_still_loads(tmp_path: Path):
    event = _event(1)
    path = tmp_path / "sowing" / "rec-1.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"record_version": 1, "event_id": "e", "state": "draft"}), encoding="utf-8")
    assert RecordLedger(tmp_path).load(event).optional_sections == []


def test_a_kebele_table_in_the_config_translates_what_is_sent(tmp_path):
    table = tmp_path / "kebele.csv"
    table.write_text("old_code,kebele,woreda,zone,region\n100109888001,ET07011004,ET070110,ET0701,ET07\n", encoding="utf-8")
    registry = Registry(kebele_codes=str(table))
    populator = EventPopulator(tmp_path / "a", tmp_path / "d", registry_submitter=registry)
    event = _event(1, "planned")
    event.record["cs_sowing_details"][0].update(kebele="100109888001", woreda="ET070110")

    populator.populate(event, require_approval=False)

    assert registry.intakes["sub-1"]["sections"]["sowing"][0]["kebele"] == "ET07011004"


def test_lock_wait_ends_with_a_try_later_error(tmp_path: Path):
    with exclusive(tmp_path / ".lock"):
        with pytest.raises(StateBusy):
            with exclusive(tmp_path / ".lock", wait_seconds=0.3):
                pass


def test_reordered_rows_keep_the_ids_of_their_plots():
    first = prepare_section_rows("cs_sowing_details", [{"land_id": "A"}, {"land_id": "B"}], root_id="r")
    moved = prepare_section_rows("cs_sowing_details", [{"land_id": "B"}, {"land_id": "A"}], root_id="r")
    ids = lambda rows: {row["land_id"]: row["internal_record_id"] for row in rows}
    assert ids(first) == ids(moved) and len(set(ids(first).values())) == 2


def test_intake_made_before_the_ledger_is_updated_not_duplicated(tmp_path: Path):
    registry = Registry()
    first = _event(1, "planned", area=1.0)
    _run(tmp_path, registry, first)
    shutil.rmtree(tmp_path / "records")  # as on a volume written by the previous version
    populator = EventPopulator(tmp_path / "approval_queue", tmp_path / "direct_applied",
                               registry_submitter=registry)
    stored = {first.event_id: first.raw}

    assert populator.adopt_earlier_intakes(stored.get) == 1
    assert populator.adopt_earlier_intakes(stored.get) == 0
    populator.populate(_event(2, "started", area=2.5), require_approval=False)

    assert registry.created == 1
    assert registry.intakes["sub-1"]["sections"]["sowing"][0]["area_sown"] == "2.5"

