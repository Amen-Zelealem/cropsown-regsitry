"""The crop year is a Master Data list (CROP_YEAR), as the production season is CROP_SEASON.

A season outlives its calendar year (late harvest, offline ODK form, file import), so the
registry no longer compares the year with today's date. Which years are open is data: the list
in Master Data, checked by the platform on every channel, and the same list in the ODK forms.
A year is added to the list in Master Data before 1 January, or records for it are refused."""
import asyncio
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import openpyxl
import pytest
import yaml

from seed_rows import sections, widgets

REPO = Path(__file__).resolve().parents[2]
FORMS = ("plan", "prep", "sown", "harvest")
OPEN_YEARS = {"2026", "2027"}
YEAR_LABELS = {"2026": "2019 Ethiopian calendar (2026)", "2027": "2020 Ethiopian calendar (2027)"}
SEASON_SECTIONS = ("cropsown_intake_season_section_01", "cropsown_common_intake_season_section_01",
                   "cropsown_cropsown_record_section_01")


def crop_year_widgets():
    return [(section_id, w) for section_id, ui in sections().items() for w in widgets(ui)
            if w.get("widget-id") == "crop_year"]


def test_every_crop_year_input_reads_the_list():
    found = crop_year_widgets()
    assert {section_id for section_id, _ in found} == set(SEASON_SECTIONS)
    inputs = [w for _, w in found if w["widget-type"] == "input"]
    assert len(inputs) == 3
    for widget in inputs:
        assert widget["widget"] == "select"
        assert widget["widget-data-source"]["params"]["attribute_id"] == "CROP_YEAR"
        assert widget["widget-data-source"]["labelKey"] == "value_display"
        assert widget["widget-data-source"]["valueKey"] == "value_code"


def test_the_year_is_required_where_it_is_entered():
    entered = [w for _, w in crop_year_widgets() if not w["widget-readonly"]]
    assert len(entered) == 2 and all(w["widget-required"] is True for w in entered)


def test_the_record_view_shows_the_crop_year_label_read_only():
    shown = [w for section_id, w in crop_year_widgets() if section_id == "cropsown_cropsown_record_section_01"]
    assert len(shown) == 1
    widget = shown[0]
    assert widget["widget"] == "select" and widget["widget-readonly"] is True
    assert widget["widget-data-source"]["params"]["attribute_id"] == "CROP_YEAR"
    assert widget["widget-data-source"]["labelKey"] == "value_display"
    assert widget["widget-data-source"]["valueKey"] == "value_code"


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
            for year in ("2024", "2025", "2028", "20x6"):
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
    year_choices = {row["name"]: row["label"] for row in rows("choices") if row.get("list_name") == "crop_year"}
    assert year_choices == YEAR_LABELS
    forms = {f["form_id"]: f for f in json.loads(
        (REPO / "odk/forms/manifest.json").read_text(encoding="utf-8"))["forms"]}
    assert forms[f"crop_sown_registry_{form}"]["master_data_lists"]["crop_year"] == "CROP_YEAR"


@pytest.fixture
def registered_attribute_messages():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_fastapi_common.context import component_registry

    from openg2p_registry_cropsown_extension.register_domain.services.attribute_messages import install_attribute_messages

    registered = component_registry[:]
    try:
        install_attribute_messages()
        yield
    finally:
        component_registry[:] = registered


@pytest.mark.parametrize("channel", ["file", "odk"])
@pytest.mark.parametrize("stage", ["planning", "cultivation", "sowing", "harvesting"])
@pytest.mark.parametrize("clustered", [False, True], ids=["independent", "clustered"])
@pytest.mark.parametrize("year", ["2026", "2025", "2024", "2029"])
def test_worker_validates_crop_year_from_each_intake_transform(
    channel, stage, clustered, year, monkeypatch, registered_attribute_messages,
):
    from openg2p_registry_core.config import Settings
    from openg2p_registry_core.errors import G2PRegistryException
    from openg2p_registry_core.services import g2p_attribute_value_validator as validation
    from openg2p_registry_core.services import intake_form_data_service as platform
    from pydantic_settings import SettingsConfigDict

    from test_file_import import BASE, CLUSTER_NEEDED, FORMS, NEEDED, render as render_file
    from test_odk_cluster_rows import render as render_odk

    section = FORMS[stage]["season"]
    cluster_section = {"planning": "cs_cluster_details", "cultivation": "cs_cultivation_cluster_details"}.get(stage)
    if channel == "file":
        data = {**BASE, **NEEDED[stage], "crop_year": year, "land_id": "L1"}
        if cluster_section and clustered:
            data.update(cluster_1_land_id="C1", cluster_1_name="FPC")
        elif not cluster_section:
            data["cluster_status"] = "CLUSTERED" if clustered else "INDEPENDENT"
            if clustered:
                data.update(cluster_land_id="C1", **CLUSTER_NEEDED[stage])
        payload = render_file(stage, data)
    else:
        key = {"planning": "planning", "cultivation": "cult_land_prep",
               "sowing": "sowing_details", "harvesting": "harvesting"}[stage]
        detail = {"land_info_id": "L1"}
        if cluster_section and clustered:
            detail["cluster_information"] = [{"cluster_land_info_id": "C1", "cluster_name": "FPC"}]
        elif not cluster_section:
            detail["cluster_status_ids"] = "clustered" if clustered else "independent"
            detail["clustered_details" if clustered else "independant_details"] = {
                "cluster_land_info_id" if clustered else "land_info_id": "C1" if clustered else "L1"
            }
            if not clustered:
                detail["independant_details"].update(
                    area_sown=1, sowing_date_gc="2026-07-01", independent_harvest_date="2026-11-01", independent_qty_harvested=8)
        payload = render_odk(**{key: [detail]}, production_season_info={
            "crop_year": int(year), "production_season": "meher"})

    if cluster_section:
        assert bool(payload.get(cluster_section)) == clustered
    else:
        assert bool(payload[FORMS[stage]["details"]][0].get("cluster_land_id")) == clustered

    # The worker reads its own environment prefix. The staff image used by
    # CI has core but does not require the Celery worker package.
    class WorkerSettings(Settings):
        model_config = SettingsConfigDict(env_prefix="registry_celery_workers_")

    chart = yaml.safe_load((REPO / "helm/openg2p-cropsown-registry/values.yaml").read_text(encoding="utf-8"))
    env = chart["registry"]["celeryWorker"]["envVars"]
    flag = "REGISTRY_CELERY_WORKERS_VALIDATE_ATTRIBUTE_VALUES"
    monkeypatch.delenv(flag, raising=False)
    if flag in env:
        monkeypatch.setenv(flag, env[flag])
    monkeypatch.setattr(validation, "_config", WorkerSettings())
    monkeypatch.setattr(validation.G2PAttributeValueValidator, "_load",
                        AsyncMock(return_value={"CROP_YEAR": OPEN_YEARS}))
    rules = importlib.import_module("openg2p_registry_cropsown_extension.register_domain.services.field_rules")
    monkeypatch.setattr(rules, "_translations", AsyncMock(return_value={}))

    match = SEASON_SECTIONS[0 if stage == "planning" else 1]
    service = object.__new__(platform.G2PIntakeFormDataService)
    submission = SimpleNamespace(submission_id="draft")
    service._get_or_create_draft_submission = AsyncMock(return_value=submission)
    service._get_section_or_error = AsyncMock(return_value=SimpleNamespace(section_ui_schema=sections()[match]))
    service._resolve_intake_form_class = AsyncMock()
    service._get_register_definition = AsyncMock(return_value=SimpleNamespace(register_mnemonic="CropSown"))
    service._get_intake_rows = AsyncMock(return_value=[])
    service._upsert_intake_rows = AsyncMock(return_value=[])
    service._delete_missing_intake_rows = AsyncMock(return_value=[])
    service._upsert_submission_section_documents = AsyncMock()
    factory = Mock()
    factory.get_domain_service.return_value = None
    monkeypatch.setattr(platform.G2PRegisterDomainFactory, "get_component", lambda: factory)
    links = SimpleNamespace(null_child_links_for_deleted_parents=AsyncMock(),
                            backfill_null_child_links_for_same_submission_parent=AsyncMock())
    monkeypatch.setattr(platform.G2PIntakeFormLinkService, "get_component", lambda: links)

    save = service.save_intake_form_submission_with_session(
        "draft", match, payload[section], "crop", "form", "crop", "worker",
        SimpleNamespace(flush=AsyncMock(), add=Mock()))
    if year == "2026":
        assert asyncio.run(save) is submission
        service._upsert_intake_rows.assert_awaited_once()
    else:
        with pytest.raises(G2PRegistryException) as caught:
            asyncio.run(save)
        assert caught.value.message == f"Crop year {year} is not allowed. Choose 2026 or 2027."
        service._upsert_intake_rows.assert_not_awaited()
