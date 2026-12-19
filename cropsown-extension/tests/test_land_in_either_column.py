"""At intake, the Sowing-after-Cultivation and Harvest-after-Sowing dates are compared for a Land
ID whether the earlier row was entered as Clustered or Independent."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import (  # noqa: E402
    cropsown_intake_validation_service as checks,
)

MASTER = (["rec-1"], "fan", "2026", "SEASON_MEHER")


class Session:
    """Rows by table name; the first table named in the statement answers."""

    def __init__(self, rows):
        self.rows = rows

    async def execute(self, statement, params=None):
        hit = next((rows for table, rows in self.rows.items() if table in str(statement)), [])
        return SimpleNamespace(fetchall=lambda: hit, fetchone=lambda: hit[0] if hit else None)


def run(check, rows, row):
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=MASTER)):
        asyncio.run(check(Session(rows), [row], "sub-1"))


def refused(check, rows, row):
    with pytest.raises(G2PRegistryException) as error:
        run(check, rows, row)
    return error.value.message


def sown(date, land_id=None, cluster_land_id=None, crop=None, name=None):
    return (land_id, crop, name, "SEASON_MEHER", None, date, None, cluster_land_id)


def clustered_harvest(date):
    return {"cluster_status": ["CLUSTERED"], "cluster_land_id": "L1", "cluster_name": "FPC",
            "cluster_harvest_date": date}


def independent_harvest(date, crop="CROP_TEFF"):
    return {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": crop, "harvest_date": date}


def test_a_clustered_harvest_before_an_independent_sowing_of_the_land_is_refused():
    rows = {"g2p_register_sowings": [sown("2026-12-24", land_id="L1", crop="CROP_TEFF")]}
    message = refused(checks.validate_harvest_against_sowing, rows, clustered_harvest("2019-04-20"))
    assert "must be after Sowing Date" in message
    run(checks.validate_harvest_against_sowing, rows, clustered_harvest("2027-04-01"))


def test_the_clusters_own_sowing_comes_before_other_sowings_of_the_land():
    rows = {"g2p_register_sowings": [sown("2026-06-01", land_id="L1", crop="CROP_TEFF"),
                                     sown("2026-08-01", cluster_land_id="L1", name="FPC")]}
    refused(checks.validate_harvest_against_sowing, rows, clustered_harvest("2026-07-01"))


@pytest.mark.parametrize("crop", ["CROP_TEFF", ""])
def test_an_independent_harvest_before_a_clustered_sowing_of_the_land_is_refused(crop):
    rows = {"g2p_register_sowings": [sown("2026-06-01", cluster_land_id="L1", name="FPC")]}
    refused(checks.validate_harvest_against_sowing, rows, independent_harvest("2026-05-01", crop))
    run(checks.validate_harvest_against_sowing, rows, independent_harvest("2026-07-01", crop))


def test_a_harvest_without_a_crop_is_compared_with_the_earliest_sowing_of_the_land():
    rows = {"g2p_register_sowings": [sown("2026-08-01", land_id="L1", crop="CROP_WHEAT"),
                                     sown("2026-06-01", land_id="L1", crop="CROP_TEFF")]}
    refused(checks.validate_harvest_against_sowing, rows, independent_harvest("2026-05-01", ""))
    run(checks.validate_harvest_against_sowing, rows, independent_harvest("2026-07-01", ""))


@pytest.mark.parametrize(("table", "cultivated", "row"), [
    ("g2p_register_cultivations", ("L1", "CROP_TEFF", "SEASON_MEHER", "2026-06-01", None),
     {"cluster_status": ["CLUSTERED"], "cluster_land_id": "L1", "cluster_name": "FPC"}),
    ("g2p_register_cultivation_clusters", ("L1", "FPC", "2026-06-01", None),
     {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": "CROP_TEFF"}),
])
def test_a_sowing_is_compared_with_the_other_kind_of_cultivation(table, cultivated, row):
    rows = {table: [cultivated]}
    message = refused(checks.validate_sowing_against_cultivation, rows, {**row, "sowing_date": "2026-05-01"})
    assert "cannot be earlier than Cultivation" in message
    run(checks.validate_sowing_against_cultivation, rows, {**row, "sowing_date": "2026-07-01"})
