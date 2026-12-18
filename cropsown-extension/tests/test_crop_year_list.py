"""The crop year is a Master Data list (CROP_YEAR), as the production season is CROP_SEASON.

A season outlives its calendar year (late harvest, offline ODK form, file import), so the
registry no longer compares the year with today's date. Which years are open is data: the list
in Master Data, checked by the platform on every channel, and the same list in the ODK forms.
A year is added to the list in Master Data before 1 January, or records for it are refused."""
import asyncio
import importlib.util
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import openpyxl
import pytest

from seed_rows import sections, widgets

REPO = Path(__file__).resolve().parents[2]
FORMS = ("plan", "prep", "sown", "harvest")
OPEN_YEARS = {"2025", "2026", "2027"}
SEASON_SECTIONS = ("cropsown_intake_season_section_01", "cropsown_common_intake_season_section_01",
                   "cropsown_cropsown_record_section_01")


def crop_year_widgets():
    return [(section_id, w) for section_id, ui in sections().items() for w in widgets(ui)
            if w.get("widget-id") == "crop_year"]


def test_every_crop_year_input_reads_the_list():
    found = crop_year_widgets()
    assert {section_id for section_id, _ in found} == set(SEASON_SECTIONS)
    inputs = [w for _, w in found if w["widget-type"] == "input"]
    assert len(inputs) == 2
    for widget in inputs:
        assert widget["widget"] == "select"
        assert widget["widget-data-source"]["params"]["attribute_id"] == "CROP_YEAR"
        assert widget["widget-data-source"]["valueKey"] == "value_code"


def test_the_year_is_required_where_it_is_entered():
    entered = [w for _, w in crop_year_widgets() if not w["widget-readonly"]]
    assert len(entered) == 2 and all(w["widget-required"] is True for w in entered)


def test_the_record_view_shows_the_stored_year_as_it_was_saved():
    shown = [w for section_id, w in crop_year_widgets() if section_id == "cropsown_cropsown_record_section_01"]
    assert [w["widget"] for w in shown] == ["display"]


def test_a_blank_year_is_refused_by_the_required_widget():
    spec = importlib.util.spec_from_file_location(
        "crop_required_fields_pure", REPO / "cropsown-extension/src/openg2p_registry_cropsown_extension/required_fields.py")
    rf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rf)
    ui = sections()["cropsown_intake_season_section_01"]
    schema = {"section-title": "Production Season", "panels": [{"widgets": list(widgets(ui))}]}
    record = {"production_season": "SEASON_MEHER"}
    for blank in ({}, {"crop_year": ""}, {"crop_year": None}):
        found = rf.section_problems(schema, False, [{**record, **blank}], {"root": {**record, **blank}}, {}, None)
        assert found == ["Production Season: fill in Crop year"]
    assert rf.section_problems(schema, False, [{**record, "crop_year": "2026"}], {"root": {}}, {}, None) == []


def test_a_year_that_is_not_on_the_list_is_refused_and_2026_is_taken():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_core.errors import G2PRegistryException
    from openg2p_registry_core.services.g2p_attribute_value_validator import G2PAttributeValueValidator

    for section_id in SEASON_SECTIONS[:2]:
        field_map = G2PAttributeValueValidator.field_map_from_ui_schema(sections()[section_id])
        assert field_map["crop_year"] == "CROP_YEAR"
        validator = G2PAttributeValueValidator()
        with patch.object(G2PAttributeValueValidator, "enabled", True), \
                patch.object(G2PAttributeValueValidator, "_load",
                             AsyncMock(return_value={"CROP_YEAR": OPEN_YEARS, "CROP_SEASON": {"SEASON_MEHER"}})):
            asyncio.run(validator.validate_records(
                [{"crop_year": "2026", "production_season": "SEASON_MEHER"}], field_map=field_map))
            for year in ("2024", "2028", "20x6"):
                with pytest.raises(G2PRegistryException) as error:
                    asyncio.run(validator.validate_records([{"crop_year": year}], field_map=field_map))
                assert f"crop_year='{year}' is not a value of CROP_YEAR" in error.value.message


def builder():
    spec = importlib.util.spec_from_file_location("build_mds_forms", REPO / "odk/tools/build_mds_forms.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_builder_reads_the_crop_year_list():
    module = builder()
    assert module.INLINE_LISTS["crop_year"] == "CROP_YEAR"
    assert module.QUESTION_TYPES["crop_year"] == "select_one crop_year"


@pytest.mark.parametrize("form", FORMS)
def test_the_odk_forms_offer_the_open_years(form):
    book = openpyxl.load_workbook(REPO / f"odk/forms/crop_sown_registry_{form}.xlsx")

    def rows(sheet):
        header = [cell.value for cell in book[sheet][1]]
        return [dict(zip(header, [cell.value for cell in row])) for row in book[sheet].iter_rows(min_row=2)]

    crop_year = [row for row in rows("survey") if row.get("name") == "crop_year"]
    assert len(crop_year) == 1
    assert crop_year[0]["type"] == "select_one crop_year" and crop_year[0]["required"] == "yes"
    assert not crop_year[0].get("constraint")
    assert {row["name"] for row in rows("choices") if row.get("list_name") == "crop_year"} == OPEN_YEARS
    forms = {f["form_id"]: f for f in json.loads(
        (REPO / "odk/forms/manifest.json").read_text(encoding="utf-8"))["forms"]}
    assert forms[f"crop_sown_registry_{form}"]["master_data_lists"]["crop_year"] == "CROP_YEAR"
