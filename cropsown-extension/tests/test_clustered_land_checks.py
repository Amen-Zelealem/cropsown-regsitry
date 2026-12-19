"""Date checks of a Clustered Sowing or Harvest row use its Land ID (cluster), not another land's records."""
import asyncio
import importlib
import re
from types import SimpleNamespace

import pytest

pytest.importorskip("openg2p_registry_core")
from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

SERVICES = "openg2p_registry_cropsown_extension.register_domain.services."
harvest_module = importlib.import_module(SERVICES + "g2p_register_domain_service_harvest")
sowing_module = importlib.import_module(SERVICES + "g2p_register_domain_service_sowing")
harvest = object.__new__(harvest_module.G2PRegisterDomainServiceHarvest)
sowing = object.__new__(sowing_module.G2PRegisterDomainServiceSowing)


class Session:
    """The rows of each table, filtered by the land column the query names. The first selected
    column is the date (and, for Cultivation cluster windows, the second is the end date)."""

    def __init__(self, **tables):
        self.tables = tables

    async def execute(self, statement, params=None):
        sql = str(statement)
        table = re.search(r"FROM (g2p_\w+)", sql).group(1)
        rows = self.tables.get(table, [])
        land_column = re.search(r"AND (\w*land_id) = :land_id", sql)
        if land_column:
            rows = [r for r in rows if r.get(land_column.group(1)) == params["land_id"]]
        if ":land_id IN (cluster_land_id, land_id)" in sql:
            rows = [r for r in rows if params["land_id"] in (r.get("cluster_land_id"), r.get("land_id"))]
        if "ORDER BY" in sql:
            rows = sorted(rows, key=lambda r: r["columns"][0], reverse="DESC" in sql)
        found = [r["columns"] for r in rows]
        return SimpleNamespace(fetchone=lambda: found[0] if found else None, fetchall=lambda: found)


SOWINGS = [  # a later Independent sowing on another land, then the cluster's own
    {"land_id": "L9", "columns": ("2026-09-01", "teff")},
    {"cluster_land_id": "C1", "columns": ("2026-06-01", None)},
]


def harvested(date):
    record = {"cluster_status": ["CLUSTERED"], "cluster_land_id": "C1", "cluster_harvest_date": date,
              "link_internal_record_id": "crop-1"}
    asyncio.run(harvest._validate_harvest_after_sowing(record, Session(g2p_register_sowings=SOWINGS)))


def test_a_clustered_harvest_is_compared_with_its_own_clusters_sowing():
    harvested("2026-07-01")
    with pytest.raises(G2PRegistryException) as error:
        harvested("2026-05-01")
    assert "must be after" in error.value.message


WINDOWS = [  # another cluster land's season first
    {"land_id": "C2", "columns": ("2027-01-01", "2027-03-01")},
    {"land_id": "C1", "columns": ("2026-06-01", "2026-12-31")},
]


def test_a_clustered_harvest_date_is_checked_against_its_own_clusters_season():
    record = {"cluster_land_id": "C1", "cluster_harvest_date": "2026-07-01", "submission_id": "s"}
    session = Session(g2p_intake_form_cultivation_clusters=WINDOWS)
    asyncio.run(harvest._validate_date_in_season_enhanced(record, "cluster_harvest_date", session))


def test_a_clustered_sowing_is_compared_with_its_own_clusters_cultivation():
    record = {"cluster_status": ["CLUSTERED"], "cluster_land_id": "C1", "commodity": "teff",
              "sowing_date": "2026-07-01", "submission_id": "s", "fayda_fan_id": "f", "crop_year": "2026",
              "production_season": "SEASON_MEHER"}
    session = Session(g2p_intake_form_cultivation_clusters=WINDOWS)
    asyncio.run(sowing._validate_sowing_after_cultivation(record, session))


def refused(check):
    with pytest.raises(G2PRegistryException) as error:
        asyncio.run(check)
    return error.value.message


@pytest.mark.parametrize(("status", "land", "sown_as"), [
    ("CLUSTERED", "cluster_land_id", "land_id"),
    ("INDEPENDENT", "land_id", "cluster_land_id"),
])
def test_a_changed_harvest_is_compared_with_a_sowing_of_the_land_in_either_column(status, land, sown_as):
    record = {"cluster_status": [status], land: "L1", "harvest_date": "2026-05-01",
              "link_internal_record_id": "crop-1"}
    session = Session(g2p_register_sowings=[{sown_as: "L1", "columns": ("2026-06-01", None)}])
    assert "must be after" in refused(harvest._validate_harvest_after_sowing(record, session))


@pytest.mark.parametrize(("status", "land", "table"), [
    ("CLUSTERED", "cluster_land_id", "g2p_register_cultivations"),
    ("INDEPENDENT", "land_id", "g2p_register_cultivation_clusters"),
])
def test_a_changed_sowing_is_compared_with_the_other_kind_of_cultivation(status, land, table):
    record = {"cluster_status": [status], land: "L1", "sowing_date": "2026-05-01",
              "link_internal_record_id": "crop-1"}
    session = Session(**{table: [{"land_id": "L1", "columns": ("2026-06-01", None)}]})
    assert "cannot be earlier than" in refused(sowing._validate_sowing_after_cultivation(record, session))


@pytest.mark.parametrize("sown_as", ["land_id", "cluster_land_id"])
@pytest.mark.parametrize(("status", "land"), [("CLUSTERED", "cluster_land_id"), ("INDEPENDENT", "land_id")])
def test_a_changed_harvest_is_refused_before_and_accepted_after_the_sowing_of_its_land(status, land, sown_as):
    session = Session(g2p_register_sowings=[{sown_as: "L1", "columns": ("2026-12-24", None)}])
    record = {"cluster_status": [status], land: "L1", "link_internal_record_id": "crop-1"}  # no crop
    assert "must be after" in refused(harvest._validate_harvest_after_sowing(
        {**record, "harvest_date": "2019-04-20", "cluster_harvest_date": "2019-04-20"}, session))
    asyncio.run(harvest._validate_harvest_after_sowing({**record, "harvest_date": "2027-04-01"}, session))


@pytest.mark.parametrize("cultivated_as", ["g2p_register_cultivations", "g2p_register_cultivation_clusters"])
@pytest.mark.parametrize(("status", "land"), [("CLUSTERED", "cluster_land_id"), ("INDEPENDENT", "land_id")])
def test_a_changed_sowing_is_refused_before_and_accepted_after_the_cultivation_of_its_land(status, land, cultivated_as):
    session = Session(**{cultivated_as: [{"land_id": "L1", "columns": ("2026-06-01", "teff")}]})
    record = {"cluster_status": [status], land: "L1", "commodity": "teff", "link_internal_record_id": "crop-1"}
    assert "cannot be earlier than" in refused(
        sowing._validate_sowing_after_cultivation({**record, "sowing_date": "2026-05-01"}, session))
    asyncio.run(sowing._validate_sowing_after_cultivation({**record, "sowing_date": "2026-07-01"}, session))
