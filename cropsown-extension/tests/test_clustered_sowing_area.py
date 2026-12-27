"""Clustered Sowing rows on one Land ID (cluster) and season together: Area sown, cluster may not
add up to more than Cultivation's Actual crop area (when rows carry a crop and Cultivation records
one for that land and crop) or Total cultivated area (the largest typed on the rows, else the
earlier cluster's when "Is planning record created?" is Yes)."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import (  # noqa: E402
    cropsown_intake_validation_service as checks,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_sowing import (  # noqa: E402
    G2PRegisterDomainServiceSowing,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_harvest import (  # noqa: E402
    G2PRegisterDomainServiceHarvest,
)

MASTER = (["rec-1"], "fan", "2026", "SEASON_MEHER")


class Session:
    """Answers Cultivation crop rows and earlier cluster totals for the named land."""

    def __init__(self, cultivations=(), registered=(), clusters=(), land="C1"):
        self.cultivations = {
            "g2p_intake_form_cultivations": list(cultivations),
            "g2p_register_cultivations": list(registered),
        }
        self.clusters = dict(clusters)
        self.land = land

    async def execute(self, statement, params=None):
        sql = str(statement)
        params = dict(params or {})
        cult = next((rows for tbl, rows in self.cultivations.items() if f" {tbl} " in sql), None)
        if cult is not None:
            rows = cult if params.get("land") == self.land else []
            return SimpleNamespace(
                fetchall=lambda: rows,
                fetchone=lambda: None,
                first=lambda: rows[0] if rows else None,
                scalar=lambda: None,
                scalars=lambda: SimpleNamespace(all=lambda: [], first=lambda: None),
            )
        cluster_table = next((t for t in self.clusters if f" {t} " in sql), None)
        hit = [(self.clusters[cluster_table],)] if cluster_table and params.get("land") == self.land else []
        return SimpleNamespace(
            first=lambda: hit[0] if hit else None,
            fetchall=lambda: hit,
            fetchone=lambda: hit[0] if hit else None,
            scalar=lambda: None,
            scalars=lambda: SimpleNamespace(all=lambda: [], first=lambda: None),
        )


def clustered(cluster_name, cluster_area_sown, cluster_area_hectare=30, **extra):
    return {
        "cluster_status": ["CLUSTERED"],
        "cluster_land_id": "C1",
        "cluster_name": cluster_name,
        "cluster_season": "SEASON_MEHER",
        "production_season": "SEASON_MEHER",
        "is_cluster_land_recorded": False,
        "cluster_area_hectare": cluster_area_hectare,
        "cluster_area_sown": cluster_area_sown,
        "submission_id": "sub-1",
        **extra,
    }


def sow(rows, session=None):
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=MASTER)):
        asyncio.run(G2PRegisterDomainServiceSowing().validate_domain_attributes(rows, session=session or Session()))


def refused(rows, session=None):
    with pytest.raises(G2PRegistryException) as error:
        sow(rows, session)
    return error.value.message


def test_two_clustered_rows_over_the_limit_are_refused():
    message = refused([clustered("FPC 1", 20, 30), clustered("FPC 2", 15, 30)])
    assert message == (
        "Total area sown, cluster (35 hectares) for Meher on Land ID (cluster) 'C1' "
        "cannot be more than Total cultivated area (30 hectares)."
    )


def test_two_clustered_rows_equal_or_under_the_limit_save():
    sow([clustered("FPC 1", 20, 30), clustered("FPC 2", 10, 30)])
    sow([clustered("FPC 1", 10.1, 30), clustered("FPC 2", 19.9, 30)])
    sow([clustered("FPC 1", 12, 30), clustered("FPC 2", 10, 30)])


def test_different_cluster_lands_are_not_summed():
    sow([
        clustered("FPC 1", 20, 30, cluster_land_id="C1"),
        clustered("FPC 2", 15, 30, cluster_land_id="C2"),
    ])


def test_different_seasons_on_the_same_land_are_not_summed():
    rows = [
        clustered("FPC 1", 20, 30, cluster_season="SEASON_MEHER", production_season="SEASON_MEHER"),
        clustered("FPC 2", 15, 30, cluster_season="SEASON_BELG", production_season="SEASON_BELG"),
    ]
    sow(rows)
    asyncio.run(checks.validate_area_sown_per_land(rows, None))


def test_different_typed_totals_use_the_largest_when_no_cultivation_crop_exists():
    # Typed totals 25 and 30 -> largest is 30.
    sow([clustered("FPC 1", 20, 25), clustered("FPC 2", 10, 30)])
    assert refused([clustered("FPC 1", 20, 25), clustered("FPC 2", 15, 30)]) == (
        "Total area sown, cluster (35 hectares) for Meher on Land ID (cluster) 'C1' "
        "cannot be more than Total cultivated area (30 hectares)."
    )


def test_cultivation_actual_crop_area_bounds_clustered_rows_carrying_a_crop():
    session = Session(cultivations=[("CROP_TEFF", 25)])
    sow([clustered("FPC 1", 15, 30, commodity="CROP_TEFF"), clustered("FPC 2", 10, 30, commodity="CROP_TEFF")], session)
    assert refused([
        clustered("FPC 1", 15, 30, commodity="CROP_TEFF"),
        clustered("FPC 2", 15, 30, commodity="CROP_TEFF"),
    ], session) == (
        "Total area sown, cluster (30 hectares) for Teff (Meher) on Land ID (cluster) 'C1' "
        "cannot be more than the Actual crop area (25 hectares) in Cultivation."
    )
    # Single clustered row carrying a crop is also checked against Cultivation's Actual crop area.
    assert refused([clustered("FPC 1", 28, 30, commodity="CROP_TEFF")], session) == (
        "Area sown, cluster (28 hectares) for Teff (Meher) on Land ID (cluster) 'C1' "
        "cannot be more than the Actual crop area (25 hectares) in Cultivation."
    )
    # Total cultivated area still limits rows when Cultivation's Actual crop area is larger.
    larger_cult = Session(cultivations=[("CROP_TEFF", 40)])
    assert "Total cultivated area (30 hectares)" in refused([
        clustered("FPC 1", 20, 30, commodity="CROP_TEFF"),
        clustered("FPC 2", 15, 30, commodity="CROP_TEFF"),
    ], larger_cult)
    # Same cluster name and crop on the same land and season is still refused as a duplicate.
    assert "Duplicate" in refused([
        clustered("FPC 1", 10, 30, commodity="CROP_TEFF"),
        clustered("FPC 1", 10, 30, commodity="CROP_TEFF"),
    ], session)


def test_clustered_harvest_duplicate_is_refused_without_cluster_land_id():
    rows = [
        {"cluster_status": ["CLUSTERED"], "cluster_name": "FPC 1", "land_id": "L1", "season": "MEHER"},
        {"cluster_status": ["CLUSTERED"], "cluster_name": "FPC 1", "land_id": "L1", "season": "MEHER"},
    ]
    with pytest.raises(G2PRegistryException, match="Duplicate cluster harvest entries"):
        G2PRegisterDomainServiceHarvest()._validate_no_duplicate_cluster(rows)


def test_clustered_harvest_same_name_on_different_cluster_lands_is_allowed():
    rows = [
        {"cluster_status": ["CLUSTERED"], "cluster_name": "FPC 1", "cluster_land_id": "C1", "season": "MEHER"},
        {"cluster_status": ["CLUSTERED"], "cluster_name": "FPC 1", "cluster_land_id": "C2", "season": "MEHER"},
    ]
    G2PRegisterDomainServiceHarvest()._validate_no_duplicate_cluster(rows)


def test_clustered_harvest_same_name_on_same_cluster_land_is_refused():
    rows = [
        {"cluster_status": ["CLUSTERED"], "cluster_name": "FPC 1", "cluster_land_id": "C1", "season": "MEHER"},
        {"cluster_status": ["CLUSTERED"], "cluster_name": "FPC 1", "cluster_land_id": "C1", "season": "MEHER"},
    ]
    with pytest.raises(G2PRegistryException, match="Duplicate cluster harvest entries"):
        G2PRegisterDomainServiceHarvest()._validate_no_duplicate_cluster(rows)


def test_recorded_cluster_land_total_applies_when_rows_leave_total_blank():
    session = Session(clusters={"g2p_intake_form_cultivation_clusters": 30.0})
    rows = [
        clustered("FPC 1", 20, None, is_cluster_land_recorded=True),
        clustered("FPC 2", 15, None, is_cluster_land_recorded=True),
    ]
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=MASTER)):
        with pytest.raises(G2PRegistryException) as error:
            asyncio.run(checks.validate_area_sown_per_land(rows, session))
    assert error.value.message == (
        "Total area sown, cluster (35 hectares) for Meher on Land ID (cluster) 'C1' "
        "cannot be more than Total cultivated area (30 hectares) in Cultivation cluster."
    )


def test_decimal_sums_are_formatted_cleanly_and_deleted_rows_ignored():
    assert "Total area sown, cluster (30.3 hectares)" in refused([
        clustered("FPC 1", 10.1, 30),
        clustered("FPC 2", 20.2, 30),
    ])
    sow([
        clustered("FPC 1", 20, 30),
        clustered("FPC 2", 15, 30, _delete=True),
        clustered("FPC 3", 10, 30),
    ])


def test_mixed_clustered_and_independent_rows_keep_each_sides_land_separate():
    rows = [
        {
            "cluster_status": ["CLUSTERED", "INDEPENDENT"],
            "land_id": "L1",
            "land_area": 25,
            "area_sown": 10,
            "season": "SEASON_MEHER",
            "commodity": "CROP_TEFF",
            "cluster_land_id": "C1",
            "cluster_name": "FPC 1",
            "cluster_season": "SEASON_MEHER",
            "cluster_area_hectare": 30,
            "cluster_area_sown": 20,
            "production_season": "SEASON_MEHER",
            "is_land_recorded": False,
            "is_cluster_land_recorded": False,
            "submission_id": "sub-1",
        },
        {
            "cluster_status": ["CLUSTERED", "INDEPENDENT"],
            "land_id": "L1",
            "land_area": 25,
            "area_sown": 10,
            "season": "SEASON_MEHER",
            "commodity": "CROP_MAIZE",
            "cluster_land_id": "C1",
            "cluster_name": "FPC 2",
            "cluster_season": "SEASON_MEHER",
            "cluster_area_hectare": 30,
            "cluster_area_sown": 15,
            "production_season": "SEASON_MEHER",
            "is_land_recorded": False,
            "is_cluster_land_recorded": False,
            "submission_id": "sub-1",
        },
    ]
    assert "Land ID (cluster) 'C1'" in refused(rows)
    under_cluster = [{**rows[0], "area_sown": 15, "cluster_area_sown": 10},
                     {**rows[1], "area_sown": 15, "cluster_area_sown": 15}]
    assert "Land ID 'L1'" in refused(under_cluster)
