"""Sowing with no matching Cultivation is checked against Planning: the sowing date
against the Planned date. Area sown is compared with the Actual crop area of Cultivation (see test_area_sown_within_crop_area)."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException

from openg2p_registry_cropsown_extension.register_domain.services import cropsown_intake_validation_service as checks
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_sowing import (
    G2PRegisterDomainServiceSowing,
)

MASTER = (["rec-1"], "fan", "2026", "SEASON_MEHER")


class Session:
    """Rows by table name; the first table named in the statement answers."""

    def __init__(self, rows):
        self.rows = rows

    async def execute(self, statement, params=None):
        sql = str(statement)
        table = next((t for t in self.rows if t in sql), None)
        hit = self.rows.get(table, [])
        return SimpleNamespace(fetchall=lambda: hit, fetchone=lambda: hit[0] if hit else None)


def sow_dates(rows, sowing_date):
    row = {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": "CROP_TEFF", "season": "SEASON_MEHER",
           "sowing_date": sowing_date}
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=MASTER)):
        asyncio.run(checks.validate_sowing_against_cultivation(Session(rows), [row], "sub-1"))


PLAN = {"g2p_intake_form_plannings": [("L1", "CROP_TEFF", "SEASON_MEHER", "2026-07-01")]}


def test_without_cultivation_the_sowing_date_is_checked_against_the_planned_date():
    with pytest.raises(G2PRegistryException) as error:
        sow_dates(PLAN, "2026-06-01")
    assert "Planned Date (24/10/2018) in Planning for Land ID 'L1' and Crop 'Teff'." in error.value.message
    sow_dates(PLAN, "2026-07-15")  # on or after the planned date
    sow_dates({}, "2026-06-01")  # neither Cultivation nor Planning: nothing to check


def test_cultivation_still_comes_first():
    rows = {**PLAN, "g2p_intake_form_cultivations": [("L1", "CROP_TEFF", "SEASON_MEHER", "2026-05-01", None)]}
    sow_dates(rows, "2026-06-01")  # after cultivation; the later planned date is not used
    with pytest.raises(G2PRegistryException) as error:
        sow_dates(rows, "2026-04-01")
    assert "Cultivation Date (23/08/2018) for Land ID 'L1' and Crop 'Teff'." in error.value.message


def test_sowing_uses_the_earliest_matching_cultivation_date_in_either_row_order():
    rows = {"g2p_intake_form_cultivations": [
        ("L1", "CROP_TEFF", "SEASON_MEHER", "2026-06-01", None),
        ("L1", "CROP_TEFF", "SEASON_MEHER", "2026-07-01", None),
    ]}
    sow_dates(rows, "2026-06-15")
    sow_dates({"g2p_intake_form_cultivations": list(reversed(rows["g2p_intake_form_cultivations"]))}, "2026-06-15")
    for ordered in (rows["g2p_intake_form_cultivations"], list(reversed(rows["g2p_intake_form_cultivations"]))):
        with pytest.raises(G2PRegistryException):
            sow_dates({"g2p_intake_form_cultivations": ordered}, "2026-05-15")


def test_sowing_skips_an_undated_cultivation_when_a_matching_date_exists():
    rows = {"g2p_intake_form_cultivations": [
        ("L1", "CROP_TEFF", "SEASON_MEHER", None, None),
        ("L1", "CROP_TEFF", "SEASON_MEHER", "2026-07-01", None),
    ]}
    with pytest.raises(G2PRegistryException):
        sow_dates(rows, "2026-06-15")


def test_undated_matching_cultivation_still_prevents_fallback_to_planning():
    rows = {
        "g2p_intake_form_cultivations": [("L1", "CROP_TEFF", "SEASON_MEHER", None, None)],
        "g2p_intake_form_plannings": [("L1", "CROP_TEFF", "SEASON_MEHER", "2026-07-01")],
    }
    sow_dates(rows, "2026-06-15")


# Harvest date: Sowing first, then Cultivation, then Planning.
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_harvest import (  # noqa: E402
    G2PRegisterDomainServiceHarvest,
)


def harvest_dates(rows, harvest_date):
    row = {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": "CROP_TEFF", "harvest_date": harvest_date}
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=MASTER)):
        asyncio.run(checks.validate_harvest_against_sowing(Session(rows), [row], "sub-1"))


CULT = {"g2p_intake_form_cultivations": [("L1", "CROP_TEFF", "SEASON_MEHER", "2026-08-01")]}


def test_without_sowing_the_harvest_date_is_checked_against_cultivation_then_planning():
    with pytest.raises(G2PRegistryException) as error:
        harvest_dates(CULT, "2026-07-01")
    assert "after Cultivation Date (25/11/2018)" in error.value.message
    with pytest.raises(G2PRegistryException) as error:
        harvest_dates({"g2p_intake_form_plannings": [("L1", "CROP_TEFF", "SEASON_MEHER", "2026-08-01")]}, "2026-07-01")
    assert "after Planned Date in Planning (25/11/2018)" in error.value.message
    harvest_dates(CULT, "2026-10-01")
    harvest_dates({}, "2026-01-01")  # nothing earlier: nothing to check


def test_sowing_still_comes_first_for_the_harvest_date():
    rows = {**CULT, "g2p_intake_form_sowings": [("L1", "CROP_TEFF", None, "SEASON_MEHER", None, "2026-06-01",
                                                  ["INDEPENDENT"], None)]}
    harvest_dates(rows, "2026-07-01")  # after sowing; the later cultivation date is not used


def test_harvest_uses_the_earliest_matching_sowing_date_in_either_row_order():
    sowings = [
        ("L1", "CROP_TEFF", None, "SEASON_MEHER", None, "2026-06-01", ["INDEPENDENT"], None),
        ("L1", "CROP_TEFF", None, "SEASON_MEHER", None, "2026-07-01", ["INDEPENDENT"], None),
    ]
    harvest_dates({"g2p_intake_form_sowings": sowings}, "2026-06-15")
    harvest_dates({"g2p_intake_form_sowings": list(reversed(sowings))}, "2026-06-15")
    for ordered in (sowings, list(reversed(sowings))):
        with pytest.raises(G2PRegistryException):
            harvest_dates({"g2p_intake_form_sowings": ordered}, "2026-05-15")


def test_harvest_skips_an_undated_sowing_when_a_matching_date_exists():
    sowings = [
        ("L1", "CROP_TEFF", None, "SEASON_MEHER", None, None, ["INDEPENDENT"], None),
        ("L1", "CROP_TEFF", None, "SEASON_MEHER", None, "2026-07-01", ["INDEPENDENT"], None),
    ]
    with pytest.raises(G2PRegistryException):
        harvest_dates({"g2p_intake_form_sowings": sowings}, "2026-06-15")


def test_undated_matching_cultivation_still_prevents_harvest_fallback_to_planning():
    rows = {
        "g2p_intake_form_cultivations": [("L1", "CROP_TEFF", "SEASON_MEHER", None)],
        "g2p_intake_form_plannings": [("L1", "CROP_TEFF", "SEASON_MEHER", "2026-07-01")],
    }
    harvest_dates(rows, "2026-06-15")


class DomainDateSession:
    def __init__(self, table, rows):
        self.table = table
        self.rows = rows

    async def execute(self, statement, params=None):
        hit = self.rows if self.table in str(statement) else []
        return SimpleNamespace(fetchall=lambda: hit, fetchone=lambda: hit[0] if hit else None)


def domain_date_check(method, table, rows, record, monkeypatch):
    monkeypatch.setattr(checks, "farmer_record_ids", AsyncMock(return_value=[]))
    asyncio.run(method(record, DomainDateSession(table, rows)))


@pytest.mark.parametrize("draft", [True, False])
@pytest.mark.parametrize("dates", [["2026-06-01", "2026-07-01"], ["2026-07-01", "2026-06-01"]])
def test_sowing_domain_service_uses_earliest_cultivation_date(draft, dates, monkeypatch):
    table = "g2p_intake_form_cultivations" if draft else "g2p_register_cultivations"
    rows = [(day, "CROP_TEFF") for day in dates]
    record = {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": "CROP_TEFF",
              "season": "SEASON_MEHER", "sowing_date": "2026-06-15",
              "submission_id": "sub-1" if draft else None,
              "link_internal_record_id": None if draft else "crop-1"}
    domain_date_check(G2PRegisterDomainServiceSowing()._validate_sowing_after_cultivation,
                      table, rows, record, monkeypatch)


@pytest.mark.parametrize("draft", [True, False])
@pytest.mark.parametrize("dates", [["2026-06-01", "2026-07-01"], ["2026-07-01", "2026-06-01"]])
def test_harvest_domain_service_uses_earliest_sowing_date(draft, dates, monkeypatch):
    table = "g2p_intake_form_sowings" if draft else "g2p_register_sowings"
    rows = [(day, "CROP_TEFF") for day in dates]
    record = {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": "CROP_TEFF",
              "season": "SEASON_MEHER", "harvest_date": "2026-06-15",
              "submission_id": "sub-1" if draft else None,
              "link_internal_record_id": None if draft else "crop-1"}
    domain_date_check(G2PRegisterDomainServiceHarvest()._validate_harvest_after_sowing,
                      table, rows, record, monkeypatch)


def test_harvest_domain_service_prefers_matching_crop_over_blank_crop(monkeypatch):
    rows = [("2026-06-01", None), ("2026-07-01", "CROP_TEFF")]
    record = {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": "CROP_TEFF",
              "season": "SEASON_MEHER", "harvest_date": "2026-06-15",
              "link_internal_record_id": "crop-1"}
    monkeypatch.setattr(checks, "farmer_record_ids", AsyncMock(return_value=[]))
    with pytest.raises(G2PRegistryException):
        asyncio.run(G2PRegisterDomainServiceHarvest()._validate_harvest_after_sowing(
            record, DomainDateSession("g2p_register_sowings", rows)))


def test_clustered_harvest_domain_service_uses_earliest_date_across_crop_rows(monkeypatch):
    rows = [("2026-06-01", None), ("2026-07-01", "CROP_TEFF")]
    record = {"cluster_status": ["CLUSTERED"], "cluster_land_id": "CL1", "cluster_name": "FPC",
              "commodity": "CROP_TEFF", "cluster_harvest_date": "2026-06-15",
              "link_internal_record_id": "crop-1"}
    domain_date_check(G2PRegisterDomainServiceHarvest()._validate_harvest_after_sowing,
                      "g2p_register_sowings", rows, record, monkeypatch)
