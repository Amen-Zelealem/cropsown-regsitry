"""A later crop stage may not change the Total land area of a Land ID an earlier stage holds.

The rows are what an ODK submission becomes (odk_to_crop_intake.j2) or what a file import makes (MARK), and
they are saved the way the platform saves a section: without a session, with the intake save's own
session and submission id in the context. Planned and actual values (crop, crop area) may differ."""
import asyncio
import json
import re
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from jinja2 import Environment

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import (  # noqa: E402
    crop_intake_service,
    cropsown_intake_validation_service as checks,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_cultivation import (  # noqa: E402
    G2PRegisterDomainServiceCultivation,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_harvest import (  # noqa: E402
    G2PRegisterDomainServiceHarvest,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_sowing import (  # noqa: E402
    G2PRegisterDomainServiceSowing,
)

TEMPLATE = Path(checks.__file__).resolve().parents[2] / "templates" / "odk_to_crop_intake.j2"


class Session:
    """The approved earlier-stage rows, by table. A query gets the columns it selects from the rows
    of its table with its Land ID."""

    def __init__(self, **tables):
        self.tables = {f"g2p_register_{name}": rows for name, rows in tables.items()}
        self.tables["g2p_intake_form_crop_sowns"] = [{"production_season": "SEASON_MEHER"}]

    @asynccontextmanager
    async def begin_nested(self):
        yield

    async def execute(self, statement, params=None):
        sql, params = str(statement), params or {}
        match = re.search(r"SELECT\s+(.*?)\s+FROM\s+(\w+)", sql, re.S)
        rows, columns = [], []
        if match:
            lands = params.get("lands") or [params.get("land") or params.get("land_id")]
            columns = [re.sub(r"TRIM\((\w+)\)|(\w+)::text", r"\1\2", c.strip()) for c in match[1].split(",")]
            rows = [tuple(row.get(c) for c in columns) for row in self.tables.get(match[2], [])
                    if not any(lands) or row.get("land_id") in lands]
        named = [dict(zip(columns, row)) for row in rows]
        return SimpleNamespace(
            fetchall=lambda: rows, fetchone=lambda: rows[0] if rows else None,
            first=lambda: rows[0] if rows else None, scalar=lambda: None,
            mappings=lambda: SimpleNamespace(first=lambda: named[0] if named else None),
            scalars=lambda: SimpleNamespace(all=lambda: [], first=lambda: None))


def save(service, rows, session):
    async def run():
        tokens = (crop_intake_service.submission_ctx.set("sub-1"), crop_intake_service.session_ctx.set(session))
        try:
            await service().validate_domain_attributes(rows)
        finally:
            crop_intake_service.submission_ctx.reset(tokens[0])
            crop_intake_service.session_ctx.reset(tokens[1])

    master = (["rec-1"], "001234567890", "2026", "SEASON_MEHER")
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=master)):
        asyncio.run(run())


def refused(service, rows, session):
    with pytest.raises(G2PRegistryException) as error:
        save(service, rows, session)
    return error.value.message


def odk(section, **data):
    identity = {"farmer_identity": {"farmer_id": "FR-0000000001", "fayda_id": "0000123456789012"},
                "production_season_info": {"crop_year": "2026", "production_season": "SEASON_MEHER"},
                "__system": {"submissionDate": "2026-10-20T08:00:00Z"}}
    template = Environment().from_string(TEMPLATE.read_text(encoding="utf-8"))
    return json.loads(template.render(expanded={**identity, **data}))[section]


# The season window each ODK Planning and Cultivation row carries.
WINDOW = {"start_month": 6, "start_day": 1, "end_month": 11, "end_day": 30}


def odk_cultivation(land="9657", area=30, crop="faba_bean"):
    return odk("cs_cultivation_details", cult_land_prep=[{
        "is_planning_record_created": "yes", "land_info_id": land, "land_area": area, "crop_name_id": crop,
        "crop_actual_inputs": {"actual_crop_area": 10}, **WINDOW}])


def odk_sowing(land="9657", area=None, crop="faba_bean", recorded="yes"):
    return odk("cs_sowing_details", sowing_details=[{
        "cluster_status_ids": "independent",
        "independant_details": {"is_land_recorded": recorded, "land_info_id": land, "land_area": area,
                                "crop_name_id": crop, "area_sown": 10,
                                "sowing_date_gc": "2026-10-10"}}])


def odk_harvest(land="9657", area=None, crop="faba_bean", recorded="yes"):
    return odk("cs_harvest_details", harvesting=[{
        "cluster_status_ids": "independent",
        "independant_details": {"is_land_recorded": recorded, "land_info_id": land, "land_area": area,
                                "actual_crop_name": crop, "independent_area_harvested": 8,
                                "independent_harvest_date": "2026-10-18", "independent_qty_harvested": 8}}])


def stage(land_area, commodity="faba_bean", **extra):
    return {"land_id": "9657", "land_area": land_area, "commodity": commodity, "season": "SEASON_MEHER", **extra}


MARK = {"sync_id": "INGESTED"}  # what the templates write on a row that is not from the form
PLANNED = {"plannings": [stage(30)]}
CULTIVATED = {**PLANNED, "cultivations": [stage(30, actual_crop_area=20)]}
SOWN = {**CULTIVATED, "sowings": [stage(None, sowing_date="2026-10-01", cluster_status=["INDEPENDENT"])]}

CULTIVATION, SOWING, HARVEST = (G2PRegisterDomainServiceCultivation, G2PRegisterDomainServiceSowing,
                                G2PRegisterDomainServiceHarvest)


def changed_area(area, stage_name, was=30):
    return (f"Total land area ({area} hectares) for Land ID '9657' is not the Total land area ({was} hectares) "
            f"in {stage_name}. A plot's Total land area stays the same from stage to stage: correct it or the "
            "Land ID.")


@pytest.mark.parametrize("service, rows, earlier", [
    (CULTIVATION, odk_cultivation, PLANNED), (SOWING, odk_sowing, CULTIVATED), (HARVEST, odk_harvest, SOWN)])
def test_odk_rows_that_agree_with_the_earlier_stage_are_saved(service, rows, earlier):
    save(service, rows(), Session(**earlier))


@pytest.mark.parametrize("answer", ["yes", "no"])
def test_odk_cultivation_with_a_changed_total_land_area_is_refused(answer):
    rows = odk_cultivation(area=20)
    rows[0]["is_planning_record_created"] = answer == "yes"
    assert refused(CULTIVATION, rows, Session(**PLANNED)) == changed_area(20, "Planning")


def test_odk_sowing_with_a_changed_total_land_area_is_refused():
    assert refused(SOWING, odk_sowing(area=20, recorded="no"), Session(**CULTIVATED)) == changed_area(20, "Cultivation")
    assert refused(SOWING, odk_sowing(area=20, recorded="no"), Session(**PLANNED)) == changed_area(20, "Planning")


def test_odk_harvest_with_a_changed_total_land_area_is_refused():
    assert refused(HARVEST, odk_harvest(area=20, recorded="no"), Session(**SOWN)) == changed_area(20, "Cultivation")
    sown_on_20 = {"sowings": [stage(20, sowing_date="2026-10-01")]}
    assert refused(HARVEST, odk_harvest(area=25, recorded="no"), Session(**sown_on_20)) == changed_area(
        25, "Sowing", was=20)


@pytest.mark.parametrize("service, rows, earlier, what", [
    (CULTIVATION, odk_cultivation, PLANNED, "No planning record found"),
    (SOWING, odk_sowing, CULTIVATED, "No planning or cultivation record found"),
    (HARVEST, odk_harvest, SOWN, "No planning or cultivation record found")])
def test_odk_rows_with_a_changed_land_id_are_refused(service, rows, earlier, what):
    assert f"{what} for Land ID" in refused(service, rows(land="1111"), Session(**earlier))


def not_cultivated(crop="Teff", recorded="Faba bean", label="Land ID"):
    return (f"Crop '{crop}' in Sowing is not recorded for {label} '9657' in Cultivation. Sow a crop "
            f"Cultivation recorded for this land ({recorded}), or check the Land ID.")


def test_a_changed_crop_keeps_the_rule_of_its_stage():
    # Planned and actual crops may differ; sowing is of a crop Cultivation recorded for the land,
    # harvest of a crop recorded for it.
    save(CULTIVATION, odk_cultivation(crop="teff"), Session(**PLANNED))
    assert refused(SOWING, odk_sowing(crop="teff"), Session(**CULTIVATED)) == not_cultivated()
    assert "is not recorded for Land ID '9657' in Sowing" in refused(HARVEST, odk_harvest(crop="teff"),
                                                                    Session(**SOWN))


@pytest.mark.parametrize("service, row, earlier, stage_name", [
    (CULTIVATION, {"is_planning_record_created": True, "actual_crop_area": 10}, PLANNED, "Planning"),
    (SOWING, {"cluster_status": ["INDEPENDENT"], "is_land_recorded": False, "area_sown": 10,
              "sowing_date": "2026-10-10"}, CULTIVATED, "Cultivation"),
    (HARVEST, {"cluster_status": ["INDEPENDENT"], "is_land_recorded": False, "area_harvested": 8,
               "harvest_date": "2026-10-18"}, SOWN, "Cultivation")])
def test_file_rows_with_a_changed_total_land_area_are_refused(service, row, earlier, stage_name):
    row = {**row, **MARK}
    save(service, [stage(30, **row)], Session(**earlier))
    assert refused(service, [stage(20, **row)], Session(**earlier)) == changed_area(20, stage_name)


def test_a_land_no_earlier_stage_holds_takes_its_own_total_land_area():
    row = {"cluster_status": ["INDEPENDENT"], "is_land_recorded": False, "area_sown": 10,
           "sowing_date": "2026-10-10", **MARK}
    save(SOWING, [{**stage(20, **row), "land_id": "1111"}], Session(**CULTIVATED))
    save(SOWING, [stage(20, **row)], Session())


FILE_SOWING = {**MARK, "cluster_status": ["INDEPENDENT"], "is_land_recorded": False, "area_sown": 10,
              "sowing_date": "2026-10-10"}


def test_a_file_sowing_of_a_crop_cultivation_did_not_record_is_refused():
    save(SOWING, [stage(30, **FILE_SOWING)], Session(**CULTIVATED))
    assert refused(SOWING, [stage(30, "teff", **FILE_SOWING)], Session(**CULTIVATED)) == not_cultivated()


def test_a_sowing_of_any_crop_recorded_for_the_land_is_saved():
    both = {"cultivations": [stage(30), stage(30, "teff")]}
    save(SOWING, [stage(30, "teff", **FILE_SOWING)], Session(**both))


@pytest.mark.parametrize("earlier", [
    {}, PLANNED,
    {"cultivations": [{**stage(30), "land_id": "1111"}]},
    {"cultivations": [{**stage(30), "season": "SEASON_BELG"}]},
])
def test_a_land_cultivation_has_no_row_for_in_the_season_takes_any_crop(earlier):
    save(SOWING, [stage(30, "teff", **FILE_SOWING)], Session(**earlier))


def test_a_crop_cultivated_in_this_intake_or_in_the_record_is_accepted():
    session = Session(cultivations=[stage(30)])
    session.tables["g2p_intake_form_cultivations"] = [stage(30, "teff")]
    for crop in ("teff", "faba_bean"):
        save(SOWING, [stage(30, crop, **FILE_SOWING)], session)


def test_a_clustered_sowing_is_held_to_the_crops_of_its_cultivation_cluster():
    row = {"cluster_status": ["CLUSTERED"], "cluster_land_id": "9657", "cluster_name": "FPC",
           "season": "SEASON_MEHER", "cluster_area_hectare": 30, "cluster_area_sown": 10,
           "sowing_date": "2026-10-10", **MARK}
    cluster = Session(cultivation_clusters=[{"land_id": "9657", "cluster_name": "FPC", "season": "SEASON_MEHER",
                                             "primary_commodity": "faba_bean", "secondary_commodity": "maize"}])
    save(SOWING, [{**row, "commodity": "maize"}], cluster)
    assert refused(SOWING, [{**row, "commodity": "teff"}], cluster) == not_cultivated(
        recorded="Faba bean, Maize", label="Land ID (cluster)")
