"""Area sown is at or below the Actual crop area of the same Land ID and crop in the farmer's
Cultivation row, and still at or below Total land area (Total cultivated area for a Clustered row).
No Cultivation row for that land and crop: nothing to compare, nothing refused. Area harvested is
checked only against Total land area."""
import asyncio
from pathlib import Path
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
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_sowing import (  # noqa: E402
    G2PRegisterDomainServiceSowing,
)

SERVICES = Path(checks.__file__).resolve().parent


class Session:
    """`cultivations` are the (crop, Actual crop area) rows of Land ID L1 in the intake; `registered`
    those in the farmer's registered Cultivation records. Nothing else is found."""

    def __init__(self, cultivations=(), registered=()):
        self.cultivations, self.registered, self.queries = list(cultivations), list(registered), []

    async def execute(self, statement, params=None):
        sql = str(statement)
        self.queries.append((sql, dict(params or {})))
        rows = []
        if " g2p_intake_form_cultivations " in sql and params.get("land") == "L1":
            rows = self.cultivations
        elif " g2p_register_cultivations " in sql and params.get("land") == "L1":
            rows = self.registered
        return SimpleNamespace(fetchall=lambda: rows, fetchone=lambda: None, scalar=lambda: None,
                               first=lambda: None,
                               scalars=lambda: SimpleNamespace(all=lambda: [], first=lambda: None))


def sowing(session=None, **row):
    record = {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": "CROP_TEFF",
              "season": "SEASON_MEHER", "production_season": "SEASON_MEHER", "is_land_recorded": False, "land_area": 20.0,
              "submission_id": "sub-1", **row}
    session = session or Session()
    master = (["rec-1"], "fan", "2026", "SEASON_MEHER")
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=master)):
        asyncio.run(G2PRegisterDomainServiceSowing().validate_domain_attributes([record], session=session))
    return session


def harvest(**row):
    record = {"cluster_status": ["INDEPENDENT"], "land_id": "L1", "commodity": "CROP_TEFF",
              "season": "SEASON_MEHER", "production_season": "SEASON_MEHER", "is_land_recorded": False, "submission_id": "sub-1", **row}
    asyncio.run(G2PRegisterDomainServiceHarvest().validate_domain_attributes([record], session=Session()))


def refused(**row):
    with pytest.raises(G2PRegistryException) as error:
        sowing(**row)
    return error.value.message


TEFF_10 = [("CROP_TEFF", 10), ("CROP_QUINOA", 5)]


def test_area_sown_at_the_actual_crop_area_is_accepted():
    sowing(Session(TEFF_10), area_sown=10)
    sowing(Session(TEFF_10), area_sown=9.5)


def test_area_sown_above_the_actual_crop_area_names_the_land_the_crop_and_both_areas():
    message = refused(session=Session(TEFF_10), area_sown=20)
    assert message == ("Area sown (20 hectares) for Teff on Land ID 'L1' cannot be more than "
                       "the Actual crop area (10 hectares) in Cultivation.")


def test_each_crop_is_compared_with_its_own_cultivation_row():
    sowing(Session(TEFF_10), commodity="CROP_QUINOA", area_sown=5)
    assert "Quinoa" in refused(session=Session(TEFF_10), commodity="CROP_QUINOA", area_sown=6)


def test_a_registered_cultivation_record_is_used_when_the_intake_has_none():
    sowing(Session(registered=TEFF_10), area_sown=10)
    assert "Actual crop area (10 hectares)" in refused(session=Session(registered=TEFF_10), area_sown=11)


def test_no_cultivation_row_for_the_land_and_crop_refuses_nothing():
    # The farmer may sow a crop Cultivation did not record: only Total land area limits it.
    sowing(Session(), area_sown=15)
    sowing(Session([("CROP_QUINOA", 5)]), area_sown=15)
    sowing(Session([("CROP_TEFF", None)]), area_sown=15)


def test_total_land_area_is_still_enforced():
    assert "Area sown (25 hectares) cannot be more than Total land area (20 hectares)." in refused(
        session=Session([("CROP_TEFF", 30)]), area_sown=25)
    sowing(Session([("CROP_TEFF", 30)]), area_sown=20)


def test_clustered_area_sown_is_checked_against_total_cultivated_area():
    row = {"cluster_status": ["CLUSTERED"], "cluster_land_id": "C1", "cluster_name": "FPC 1",
           "cluster_season": "SEASON_MEHER", "cluster_area_hectare": 3.0}
    sowing(**row, cluster_area_sown=3.0)
    assert "cannot be more than Total cultivated area (3 hectares)" in refused(**row, cluster_area_sown=3.5)


def test_area_harvested_up_to_total_land_area_is_accepted_and_more_is_refused():
    harvest(area_harvested=1.8, land_area=2.0)
    with pytest.raises(G2PRegistryException) as error:
        harvest(area_harvested=2.5, land_area=2.0)
    assert "Area harvested (2.5 hectares) cannot be more than Total land area (2 hectares)." in error.value.message
