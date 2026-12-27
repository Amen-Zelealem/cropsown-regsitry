"""Cultivation rows ask "Is there an approved plan?"; the land details always show, Yes is checked."""
import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException

from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_cultivation import (
    G2PRegisterDomainServiceCultivation,
)
from seed_rows import sections, widgets

MASTER = "openg2p_registry_cropsown_extension.register_domain.services.cropsown_intake_validation_service.get_master_records_for_submission"


class Session:
    """Answers the two Planning lookups: rows of this intake, rows of the farmer's records."""

    def __init__(self, intake=False, registered=False, planning=None):
        self.intake, self.registered, self.calls = intake, registered, []
        self.planning = planning or {}

    async def execute(self, statement, params=None):
        sql = str(statement)
        self.calls.append(sql)
        hit = self.intake if "g2p_intake_form_plannings" in sql else self.registered
        row = (self.planning or {"land_area": None}) if hit else None
        return SimpleNamespace(first=lambda: (1,) if hit else None,
                               mappings=lambda: SimpleNamespace(first=lambda: row))


def check(record, session, master_ids=("rec-1",)):
    service = G2PRegisterDomainServiceCultivation()
    with patch(MASTER, new=AsyncMock(return_value=(list(master_ids), "fan", "2026", "SEASON_MEHER"))):
        asyncio.run(service._validate_planning_record_exists(record, session))


def test_yes_with_the_land_in_this_intakes_planning_passes():
    check({"is_planning_record_created": True, "land_id": "121", "submission_id": "sub-1"}, Session(intake=True))


def test_yes_with_the_land_in_the_farmers_planning_of_the_season_passes():
    check({"is_planning_record_created": True, "land_id": "121", "submission_id": "sub-1"}, Session(registered=True))


def test_yes_without_a_matching_planning_row_is_refused():
    with pytest.raises(G2PRegistryException) as error:
        check({"is_planning_record_created": True, "land_id": "12", "submission_id": "sub-1"}, Session())
    assert "No planning record found for Land ID '12'" in error.value.message


PLANNING = {"commodity": "CROP_MAIZE", "season": "SEASON_MEHER", "land_area": 2.25, "ownership_type": "OWNED", "region": "ET04", "zone": "ET0404",
            "crop_category": "CEREALS", "water_source": "RAIN", "start_gc": "2026-06-01", "latitude": None}


def test_yes_fills_the_empty_land_and_crop_details_from_the_planning_row():
    record = {"is_planning_record_created": True, "land_id": "121", "submission_id": "sub-1", "commodity": "CROP_MAIZE"}
    check(record, Session(intake=True, planning=PLANNING))
    assert record["land_area"] == 2.25 and record["ownership_type"] == "OWNED"
    assert (record["region"], record["zone"]) == ("ET04", "ET0404")
    assert record["crop_category"] == "CEREALS" and record["start_gc"] == "2026-06-01"
    assert "latitude" not in record  # Planning has none either


def test_the_farmers_registered_planning_fills_a_record_too():
    record = {"is_planning_record_created": True, "land_id": "121", "submission_id": "sub-1"}
    check(record, Session(registered=True, planning=PLANNING))
    assert record["land_area"] == 2.25


def test_what_the_user_entered_is_kept_and_actuals_are_never_filled():
    record = {"is_planning_record_created": True, "land_id": "121", "submission_id": "sub-1",
              "land_area": 3, "region": "  "}
    check(record, Session(intake=True, planning={**PLANNING, "planned_area": 1, "actual_crop_area": 9}))
    assert record["land_area"] == 3 and record["region"] == "ET04"
    assert "planned_area" not in record and "actual_crop_area" not in record


def test_a_matching_planning_row_fills_the_empty_details_whatever_the_answer():
    for answer in (False, None):
        record = {"is_planning_record_created": answer, "land_id": "121", "submission_id": "sub-1"}
        check(record, Session(intake=True, planning=PLANNING))
        assert record["land_area"] == 2.25 and record["region"] == "ET04"


def test_what_the_user_entered_is_kept_when_the_answer_is_no():
    record = {"is_planning_record_created": False, "land_id": "121", "submission_id": "sub-1", "land_area": 3}
    check(record, Session(intake=True, planning=PLANNING))
    assert record["land_area"] == 3 and record["region"] == "ET04"


def test_no_matching_planning_row_leaves_the_row_as_entered_and_is_not_refused_for_no():
    for answer in (False, None):
        record = {"is_planning_record_created": answer, "land_id": "12", "submission_id": "sub-1"}
        check(record, Session())
        assert record == {"is_planning_record_created": answer, "land_id": "12", "submission_id": "sub-1"}


def test_an_edited_record_is_checked_against_its_own_planning():
    with pytest.raises(G2PRegistryException):
        check({"is_planning_record_created": True, "land_id": "12", "link_internal_record_id": "rec-9"}, Session(),
              master_ids=())


def test_the_land_details_show_whatever_the_answer_is():
    columns = {c["column-key"]: c for w in widgets(sections()["cropsown_cultivation_details_section_01"]) for c in w.get("widget-data-columns", [])}
    assert columns["is_planning_record_created"]["widget-label"] == "Is there an approved plan?"
    for key in ("plot_category", "ownership_type", "soil_fertility_type", "region", "kebele", "latitude",
                "longitude"):
        assert "is_planning_record_created" not in str(columns[key]), key  # grey from the plan on a Yes row
    for key in ("is_planning_record_created", "plot_category", "ownership_type", "region"):
        assert not columns[key].get("widget-required"), key  # ODK and file import do not send the answer yet


def test_the_crop_location_is_on_every_row_after_the_actual_yield():
    columns = {c["column-key"]: c for w in widgets(sections()["cropsown_cultivation_details_section_01"]) for c in w.get("widget-data-columns", [])}
    keys = list(columns)
    location = ["crop_map_location", "crop_latitude", "crop_longitude"]
    start = keys.index("actual_yield") + 1
    assert keys[start:start + 3] == location
    for key in location:
        assert "is_planning_record_created" not in str(columns[key]), key  # shown whatever the answer
    from openg2p_registry_cropsown_extension.register_domain.models.cultivation import G2PRegisterCultivation
    from openg2p_registry_cropsown_extension.register_domain.schemas.cultivation import G2PRegisterSchemaCultivation
    for key in ("crop_latitude", "crop_longitude"):
        assert key in G2PRegisterCultivation.__table__.columns
        assert key in G2PRegisterSchemaCultivation.model_fields
