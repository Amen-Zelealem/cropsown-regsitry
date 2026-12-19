"""The ODK forms send some crops as bare codes (teff, faba_bean) and the staff UI stores the list
code (CROP_TEFF). Every crop check treats the two as one crop; different crops still differ."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import (  # noqa: E402
    cropsown_intake_validation_service as checks,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_harvest import (  # noqa: E402
    G2PRegisterDomainServiceHarvest,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_infestation import (  # noqa: E402
    G2PRegisterDomainServiceInfestation,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_sowing import (  # noqa: E402
    G2PRegisterDomainServiceSowing,
)
from openg2p_registry_cropsown_extension.register_domain.services.harvest_metrics import matching_row  # noqa: E402

MASTER = (["rec-1"], "fan", "2026", "SEASON_MEHER")

# (one form, the other form): both directions are checked.
FORMS = [("teff", "CROP_TEFF"), ("PURSLANE", "CROP_PURSLANE"), ("faba_bean", "CROP_FABA_BEAN")]
BOTH_WAYS = FORMS + [(b, a) for a, b in FORMS]


class Session:
    """Rows by table name; the first table named in the statement answers."""

    def __init__(self, rows):
        self.rows = rows

    async def execute(self, statement, params=None):
        sql = str(statement)
        hit = next((held for table, held in self.rows.items() if table in sql), [])
        return SimpleNamespace(fetchall=lambda: hit, fetchone=lambda: hit[0] if hit else None)


def run(check, *args):
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=MASTER)):
        asyncio.run(check(*args))


def refusal(check, *args) -> str:
    with pytest.raises(G2PRegistryException) as error:
        run(check, *args)
    return error.value.message


def record(commodity, **extra):
    return {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": commodity,
            "season": "SEASON_MEHER", "submission_id": "sub-1", **extra}


@pytest.mark.parametrize("first, second", BOTH_WAYS + [
    ("teff", "CROP_COMMODITY_TEFF"), ("Faba bean", "CROP_FABA_BEAN"), (" crop_teff ", "TEFF"),
])
def test_every_form_of_a_crop_matches(first, second):
    assert checks.commodity_matches(first, second)


@pytest.mark.parametrize("first, second", [
    ("teff", "CROP_MAIZE"), ("faba_bean", "CROP_FIELD_PEA"), ("CROP_MILLET", "CROP_PEARL_MILLET"),
    ("pepper", "CROP_BLACK_PEPPER"), ("CROP_COMMODITY_1", "CROP_COMMODITY_10"), ("teff", ""), (None, None),
])
def test_different_crops_still_differ(first, second):
    assert not checks.commodity_matches(first, second)


@pytest.mark.parametrize("sown, cultivated", BOTH_WAYS)
def test_sowing_accepts_the_cultivated_crop_in_either_form(sown, cultivated):
    session = Session({"g2p_intake_form_cultivations": [(cultivated, "SEASON_MEHER")]})
    run(checks.validate_sown_crop_cultivated, record(sown), session)


def test_sowing_still_refuses_a_crop_cultivation_did_not_record():
    session = Session({"g2p_intake_form_cultivations": [("teff", "SEASON_MEHER")]})
    assert "Crop 'Maize' in Sowing is not recorded" in refusal(
        checks.validate_sown_crop_cultivated, record("CROP_MAIZE"), session)


@pytest.mark.parametrize("harvested, sown", BOTH_WAYS)
def test_harvest_accepts_the_sown_crop_in_either_form_and_checks_its_date(harvested, sown):
    session = Session({"g2p_register_sowings": [
        ("L1", sown, None, "SEASON_MEHER", None, "2026-07-01", ["INDEPENDENT"], None)]})
    run(checks.validate_harvest_against_sowing, session, [record(harvested, harvest_date="2026-12-01")], "sub-1")
    assert "must be after Sowing Date" in refusal(
        checks.validate_harvest_against_sowing, session, [record(harvested, harvest_date="2026-06-15")], "sub-1")


@pytest.mark.parametrize("harvested, earlier", BOTH_WAYS)
@pytest.mark.parametrize("table, stage", [("cultivations", "Cultivation Date"),
                                          ("plannings", "Planned Date in Planning")])
def test_harvest_without_sowing_accepts_either_form_and_checks_its_date(harvested, earlier, table, stage):
    session = Session({f"g2p_register_{table}": [("L1", earlier, "SEASON_MEHER", "2026-06-01")]})
    run(checks.validate_harvest_against_sowing, session, [record(harvested, harvest_date="2026-12-01")], "sub-1")
    assert f"must be after {stage}" in refusal(
        checks.validate_harvest_against_sowing, session, [record(harvested, harvest_date="2026-05-15")], "sub-1")


@pytest.mark.parametrize("sown, earlier", BOTH_WAYS)
@pytest.mark.parametrize("table, row, stage", [
    ("cultivations", ("2026-06-01", None), "Cultivation Date"),
    ("plannings", ("2026-06-01",), "Planned Date"),
])
def test_sowing_date_is_checked_against_the_earlier_row_in_either_form(sown, earlier, table, row, stage):
    session = Session({f"g2p_intake_form_{table}": [("L1", earlier, "SEASON_MEHER", *row)]})
    assert f"cannot be earlier than {stage}" in refusal(
        checks.validate_sowing_against_cultivation, session, [record(sown, sowing_date="2026-05-15")], "sub-1")


@pytest.mark.parametrize("sown, cultivated", BOTH_WAYS)
def test_area_sown_is_limited_by_the_same_crops_cultivated_area_in_either_form(sown, cultivated):
    session = Session({"g2p_intake_form_cultivations": [(cultivated, 10)]})
    run(checks.validate_area_sown_within_crop_area, record(sown, area_sown=10), session)
    assert "Actual crop area (10 hectares) in Cultivation" in refusal(
        checks.validate_area_sown_within_crop_area, record(sown, area_sown=12), session)


@pytest.mark.parametrize("first, second", BOTH_WAYS)
def test_clustered_rows_of_one_crop_in_both_forms_are_added_up(first, second):
    session = Session({"g2p_intake_form_cultivations": [(first, 10)]})
    rows = [{"cluster_status": ["CLUSTER"], "cluster_land_id": "C1", "commodity": crop, "cluster_area_sown": 6, "cluster_area_hectare": 30,
             "cluster_season": "SEASON_MEHER", "submission_id": "sub-1"} for crop in (first, second)]
    assert "Total area sown, cluster (12 hectares)" in refusal(
        checks.validate_clustered_area_sown_per_land, rows, session)


# The domain services' own earlier-record lookups, and the Harvest performance figures.


class Registry(Session):
    """Also applies the statement's crop filter, as the database would; keeps the statements run."""

    def __init__(self, rows):
        super().__init__(rows)
        self.statements = []

    async def execute(self, statement, params=None):
        self.statements.append(str(statement))
        result = await super().execute(statement, params)
        wanted = (params or {}).get("commodity_vars")
        if not wanted:
            return result
        hit = [row for row in result.fetchall() if row[1] in wanted]
        return SimpleNamespace(fetchall=lambda: hit, fetchone=lambda: hit[0] if hit else None)


def lookup(service, method, session, commodity, **extra):
    check = getattr(service(), method)
    asyncio.run(check(record(commodity, **extra), session))


# (table holding the earlier row, extra record fields): this intake's rows, and the registered ones.
SOURCES = [("g2p_intake_form_", {}), ("g2p_register_", {"submission_id": None, "link_internal_record_id": "rec-1"})]


@pytest.mark.parametrize("sown, cultivated", BOTH_WAYS)
@pytest.mark.parametrize("prefix, extra", SOURCES)
def test_sowing_service_finds_the_cultivation_row_in_either_form(sown, cultivated, prefix, extra):
    session = Registry({f"{prefix}cultivations": [("2026-06-01", cultivated)]})
    with pytest.raises(G2PRegistryException) as error:
        lookup(G2PRegisterDomainServiceSowing, "_validate_sowing_after_cultivation", session, sown,
               sowing_date="2026-05-15", **extra)
    assert "cannot be earlier than Cultivation Date" in error.value.message


@pytest.mark.parametrize("harvested, sown", BOTH_WAYS)
@pytest.mark.parametrize("prefix, extra", SOURCES)
def test_harvest_service_finds_the_sowing_row_in_either_form(harvested, sown, prefix, extra):
    session = Registry({f"{prefix}sowings": [("2026-07-01", sown)]})
    with pytest.raises(G2PRegistryException) as error:
        lookup(G2PRegisterDomainServiceHarvest, "_validate_harvest_after_sowing", session, harvested,
               harvest_date="2026-06-15", **extra)
    assert "must be after the Sowing Date" in error.value.message


@pytest.mark.parametrize("prefix, extra", SOURCES)
def test_the_service_lookups_skip_another_crop(prefix, extra):
    lookup(G2PRegisterDomainServiceSowing, "_validate_sowing_after_cultivation",
           Registry({f"{prefix}cultivations": [("2026-06-01", "CROP_MAIZE")]}), "teff",
           sowing_date="2026-05-15", **extra)
    lookup(G2PRegisterDomainServiceHarvest, "_validate_harvest_after_sowing",
           Registry({f"{prefix}sowings": [("2026-07-01", "maize")]}), "CROP_TEFF",
           harvest_date="2026-06-15", **extra)


@pytest.mark.parametrize("infested, sown", BOTH_WAYS)
def test_infestation_service_finds_the_intake_sowing_row_in_either_form(infested, sown):
    # A match in this intake ends the search: the registered records are not read.
    session = Registry({"g2p_intake_form_sowings": [(sown, "2026-07-01", None)]})
    lookup(G2PRegisterDomainServiceInfestation, "_validate_infestation_after_sowing", session, infested)
    assert len(session.statements) == 1


@pytest.mark.parametrize("harvested, earlier", BOTH_WAYS)
def test_harvest_figures_use_the_row_of_the_same_crop_in_either_form(harvested, earlier):
    rows = [{"land_id": "L1", "commodity": "CROP_MAIZE"}, {"land_id": "L1", "commodity": earlier}]
    assert matching_row(rows, {"land_id": "L1", "commodity": harvested}) is rows[1]
    assert matching_row(rows[:1], {"land_id": "L1", "commodity": harvested}) is None
