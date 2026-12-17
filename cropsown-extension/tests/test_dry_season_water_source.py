"""Irrigation (dry season) is farmed without rain: a Planning, Cultivation, Cluster or
Cultivation cluster row may not give Rainfed as its water source when its Season, else the
Production season, is Irrigation (dry season). It runs in validate_domain_attributes, so web
Next and submit, ODK, file import and change requests refuse the same row."""
import asyncio

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_cluster import (  # noqa: E402
    G2PRegisterDomainServiceCluster,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_cultivation import (  # noqa: E402
    G2PRegisterDomainServiceCultivation,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_cultivation_cluster import (  # noqa: E402
    G2PRegisterDomainServiceCultivationCluster,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_planning import (  # noqa: E402
    G2PRegisterDomainServicePlanning,
)

MESSAGE = ("Water source cannot be Rainfed when the Season is Irrigation (dry season). "
           "Choose the irrigation water source.")

# The WATER_SOURCE codes of the ETH-OAN pack the registry is seeded with (openg2p-data #94, Gen1
# codes): Rainfed is "rainfall". The earlier "WS_RAINFED" is on records saved before.
RAINFED_CODES = ("rainfall", "WS_RAINFED")
IRRIGATION_CODES = ("irrigation_ground", "irrigation_surface", "well_water", "water_harvesting", "surface_water")

SECTIONS = {
    "planning": (G2PRegisterDomainServicePlanning, {"land_id": "L1", "commodity": "CROP_TEFF"}),
    "cultivation": (G2PRegisterDomainServiceCultivation, {"land_id": "L1", "commodity": "CROP_TEFF"}),
    "cluster": (G2PRegisterDomainServiceCluster, {"land_id": "C1", "cluster_name": "FPC 1"}),
    "cultivation cluster": (G2PRegisterDomainServiceCultivationCluster, {"land_id": "C1", "cluster_name": "FPC 1"}),
}


def save(section, **fields):
    service, base = SECTIONS[section]
    record = {**base, "production_season": "SEASON_IRRIGATION", "season": "SEASON_IRRIGATION", **fields}
    asyncio.run(service().validate_domain_attributes([record], session=None))


@pytest.mark.parametrize("code", RAINFED_CODES)
@pytest.mark.parametrize("section", SECTIONS)
def test_rainfed_in_the_dry_season_is_refused(section, code):
    with pytest.raises(G2PRegistryException) as error:
        save(section, water_source=code)
    assert error.value.message == MESSAGE


@pytest.mark.parametrize("code", IRRIGATION_CODES)
@pytest.mark.parametrize("section", SECTIONS)
def test_an_irrigation_source_in_the_dry_season_is_accepted(section, code):
    save(section, water_source=code)
    save(section)  # no water source given


@pytest.mark.parametrize("section", SECTIONS)
def test_rainfed_in_the_rainy_seasons_is_accepted(section):
    for season in ("SEASON_MEHER", "SEASON_BELG"):
        save(section, production_season=season, season=season, water_source="rainfall")


def test_without_a_row_season_the_production_season_decides():
    from openg2p_registry_cropsown_extension.register_domain.services.domain_validation_utils import (
        validate_water_source_for_season,
    )

    with pytest.raises(G2PRegistryException):
        validate_water_source_for_season({"water_source": "rainfall"}, "SEASON_IRRIGATION")
    validate_water_source_for_season({"water_source": "rainfall"}, "SEASON_MEHER")
    validate_water_source_for_season({"water_source": "rainfall", "season": "SEASON_MEHER"}, None)
