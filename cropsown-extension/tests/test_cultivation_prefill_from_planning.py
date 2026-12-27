"""A Cultivation row that names its Planning row (by Land ID) takes Season, Crop, land and area from it.

These run the check the way the platform does: the intake section save calls the domain service
with the rows and no session, and the check opens the save's own session (CropIntakeService).
The Planning rows are real rows of a database; only the Farmer lookup that finds the intake is not needed.
"""
import asyncio

import pytest

pytest.importorskip("openg2p_registry_core")
pytest.importorskip("aiosqlite")

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from openg2p_registry_core.errors import G2PRegistryException
from openg2p_registry_cropsown_extension.register_domain.services import crop_intake_service
from openg2p_registry_cropsown_extension.register_domain.services.domain_validation_utils import (
    run_record_cross_validation,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_cultivation import (
    G2PRegisterDomainServiceCultivation,
)
from openg2p_registry_cropsown_extension.register_domain.services.planning_prefill import (
    PLANNING_PREFILL,
    fill_from_planning,
)
from seed_rows import sections, widgets

SUBMISSION = "sub-1"


def planning_row(**values):
    row = {"submission_id": SUBMISSION, "land_id": "121", "commodity": "CROP_MAIZE", "season": "SEASON_MEHER",
           "land_area": 2.25, "region": "ET04", "crop_category": "CEREALS", "local_name": "Bekolo",
           "water_source": "RAIN", "start_gc": "2026-06-01"}
    return {**row, **values}


def run_with_plannings(plannings, work):
    """Run work(session) with the save's session and submission set, as CropIntakeService sets them."""
    async def main():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        columns = sorted({"submission_id", "land_id", *PLANNING_PREFILL})
        async with engine.begin() as connection:
            await connection.execute(text(f"CREATE TABLE g2p_intake_form_plannings ({', '.join(columns)})"))
            for planning in plannings:
                names = [c for c in columns if c in planning]
                await connection.execute(
                    text(f"INSERT INTO g2p_intake_form_plannings ({', '.join(names)}) VALUES "
                         f"({', '.join(':' + n for n in names)})"), {n: planning[n] for n in names})
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            tokens = (crop_intake_service.submission_ctx.set(SUBMISSION), crop_intake_service.session_ctx.set(session))
            try:
                return await work(session)
            finally:
                crop_intake_service.session_ctx.reset(tokens[1])
                crop_intake_service.submission_ctx.reset(tokens[0])
        await engine.dispose()

    return asyncio.run(main())


def web_row(**values):
    """A row as the intake form posts it: no submission id, Season and Crop left for Planning."""
    return {"is_planning_record_created": True, "land_id": "121", **values}


def fill(record, plannings):
    service = G2PRegisterDomainServiceCultivation()
    run_with_plannings(plannings, lambda session: run_record_cross_validation(
        service._validate_planning_record_exists, record, None))
    return record


def test_the_row_the_platform_saves_gets_what_the_check_filled():
    record = fill(web_row(), [planning_row()])
    assert (record["season"], record["commodity"], record["land_area"]) == ("SEASON_MEHER", "CROP_MAIZE", 2.25)
    assert record["region"] == "ET04" and record["crop_category"] == "CEREALS" and record["local_name"] == "Bekolo"
    assert "submission_id" not in record  # the id the check borrowed is not added to the saved row


def test_a_row_that_answers_the_plot_question_is_filled_only_when_it_is_not_from_the_form():
    # The form saves the land the user chose with that answer; an ODK or file row (the mark) is filled as ever.
    assert "land_area" not in fill(web_row(is_plot_not_registered=False), [planning_row()])
    marked = fill(web_row(is_plot_not_registered=False, sync_id="INGESTED"), [planning_row()])
    assert (marked["season"], marked["commodity"], marked["land_area"]) == ("SEASON_MEHER", "CROP_MAIZE", 2.25)


def test_what_the_user_chose_is_kept():
    record = fill(web_row(season="SEASON_BELG", commodity="CROP_MAIZE", land_area=3), [planning_row()])
    assert (record["season"], record["land_area"]) == ("SEASON_BELG", 3)


def test_a_crop_that_differs_from_planning_takes_no_crop_details_from_it():
    record = fill(web_row(commodity="CROP_TEFF"), [planning_row()])
    assert record["commodity"] == "CROP_TEFF"  # Cultivation may differ from Planning
    assert record["land_area"] == 2.25 and record["season"] == "SEASON_MEHER"  # the land is the same
    for column in ("crop_category", "local_name", "water_source", "start_gc"):
        assert column not in record, column


def test_the_planning_row_of_the_crop_entered_is_the_one_used():
    plannings = [planning_row(commodity="CROP_TEFF", crop_category="PULSES", local_name="Tef"), planning_row()]
    record = fill(web_row(commodity="CROP_MAIZE"), plannings)
    assert (record["crop_category"], record["local_name"]) == ("CEREALS", "Bekolo")


def test_a_land_with_several_planned_crops_does_not_choose_the_crop_for_the_row():
    record = fill(web_row(), [planning_row(), planning_row(commodity="CROP_TEFF")])
    assert "commodity" not in record and "crop_category" not in record
    assert record["season"] == "SEASON_MEHER" and record["land_area"] == 2.25


def test_a_land_that_planning_does_not_hold_leaves_the_row_as_entered():
    record = fill({"is_planning_record_created": False, "land_id": "999"}, [planning_row()])
    assert record == {"is_planning_record_created": False, "land_id": "999"}


def test_a_blank_season_and_crop_are_asked_for_once_planning_has_nothing_to_give():
    service = G2PRegisterDomainServiceCultivation()
    for message, row in (("Season is required", {"commodity": "CROP_MAIZE"}), ("Crop is required", {"season": "SEASON_MEHER"})):
        record = {"is_planning_record_created": False, "land_id": "999", **row}

        async def work(session):
            await service.validate_domain_attributes([record])

        with pytest.raises(G2PRegistryException) as error:
            run_with_plannings([planning_row()], work)
        assert message in error.value.message


def test_whole_validation_fills_season_and_crop_before_asking_for_them():
    service = G2PRegisterDomainServiceCultivation()
    record = web_row()

    async def work(session):
        await service.validate_domain_attributes([record])

    try:
        run_with_plannings([planning_row()], work)
    except G2PRegistryException as error:  # a later check may refuse the row; Season and Crop must not
        assert "Season is required" not in error.message and "Crop is required" not in error.message
    assert (record["season"], record["commodity"]) == ("SEASON_MEHER", "CROP_MAIZE")


def test_fill_from_planning_names_what_it_fills():
    record = {}
    fill_from_planning(record, {"commodity": "CROP_MAIZE", "season": "S", "land_area": 1.0, "match_count": 1})
    assert record == {"commodity": "CROP_MAIZE", "season": "S", "land_area": 1.0}


def test_season_and_crop_are_asked_on_the_form_only_when_there_is_no_planning_row_to_fill_them():
    columns = {c["column-key"]: c for w in widgets(sections()["cropsown_cultivation_details_section_01"])
               for c in w.get("widget-data-columns", [])}
    for key in ("season", "commodity"):
        assert not columns[key].get("widget-required"), key
        rule = columns[key]["widget-data-options"]
        assert rule["action"] == "require"
        assert rule["condition"] == {"field": "is_planning_record_created", "value": False, "operator": "equals"}


def test_the_crop_location_comes_from_the_plan_of_the_same_crop():
    plan = planning_row(crop_latitude="9.0123456", crop_longitude="38.7654321")
    record = fill(web_row(), [plan])
    assert (record["crop_latitude"], record["crop_longitude"]) == ("9.0123456", "38.7654321")
    # only what the row leaves empty is filled
    record = fill(web_row(crop_latitude="8.1", crop_longitude="39.2"), [plan])
    assert (record["crop_latitude"], record["crop_longitude"]) == ("8.1", "39.2")


def test_a_different_crop_keeps_its_own_crop_and_takes_no_crop_location():
    plan = planning_row(crop_latitude="9.0123456", crop_longitude="38.7654321")
    record = fill(web_row(commodity="CROP_TEFF"), [plan])
    assert record["commodity"] == "CROP_TEFF"
    assert "crop_latitude" not in record and "crop_longitude" not in record


def test_with_no_plan_the_crop_location_is_left_as_entered():
    record = fill({"is_planning_record_created": False, "land_id": "999", "crop_latitude": "8.1"},
                  [planning_row(crop_latitude="9.0", crop_longitude="38.0")])
    assert record == {"is_planning_record_created": False, "land_id": "999", "crop_latitude": "8.1"}


def test_planning_and_cultivation_ask_the_crop_category_before_the_crop_on_the_form():
    for section in ("cropsown_planning_details_section_01", "cropsown_cultivation_details_section_01"):
        keys = [c["column-key"] for w in widgets(sections()[section]) for c in w.get("widget-data-columns", [])]
        assert keys.index("crop_category") < keys.index("commodity"), section
