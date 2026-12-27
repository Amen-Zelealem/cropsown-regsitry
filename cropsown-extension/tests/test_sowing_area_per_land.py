"""The crops sown on one Land ID add up to no more than its Total land area, as Planning and
Cultivation add up their crop areas. The total is a row's own Total land area ("Is planning
record created?" No) or, with a Yes, the earlier land's (Cultivation first, else Planning).
Each crop is still only compared with the land, never with an earlier section's crop area."""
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

MASTER = (["rec-1"], "fan", "2026", "SEASON_MEHER")


class Session:
    """Each table named holds the land with that Total land area; any other statement finds nothing."""

    def __init__(self, totals=None):
        self.totals = totals or {}

    async def execute(self, statement, params=None):
        sql = str(statement)
        table = next((t for t in self.totals if f"SELECT land_area FROM {t} " in sql), None)
        hit = [(self.totals[table],)] if table else []
        return SimpleNamespace(first=lambda: hit[0] if hit else None, fetchall=lambda: hit,
                               fetchone=lambda: hit[0] if hit else None, scalar=lambda: None,
                               scalars=lambda: SimpleNamespace(all=lambda: [], first=lambda: None))


def row(commodity, area_sown, **extra):
    return {"cluster_status": ["INDEPENDENT"], "land_id": "plot-1", "commodity": commodity,
            "season": "SEASON_MEHER", "production_season": "SEASON_MEHER", "submission_id": "sub-1", "area_sown": area_sown, **extra}


def sow(rows, totals=None):
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=MASTER)):
        asyncio.run(G2PRegisterDomainServiceSowing().validate_domain_attributes(rows, session=Session(totals)))


def refused(rows, totals=None):
    with pytest.raises(G2PRegistryException) as error:
        sow(rows, totals)
    return error.value.message


NO = {"is_land_recorded": False, "land_area": 25}
YES = {"is_land_recorded": True}


def test_two_crops_on_a_25_ha_plot_may_not_add_up_to_45_ha():
    assert refused([row("CROP_QUINOA", 25, **NO), row("CROP_TEFF", 20, **NO)]) == (
        "Total area sown (45 hectares) across all crops for Land ID 'plot-1' "
        "cannot be more than Total land area (25 hectares).")


def test_crops_that_fit_the_plot_are_accepted():
    sow([row("CROP_QUINOA", 5, **NO), row("CROP_TEFF", 20, **NO)])


def test_with_a_yes_the_total_is_the_earlier_lands():
    totals = {"g2p_intake_form_cultivations": 25.0}
    assert refused([row("CROP_QUINOA", 25, **YES), row("CROP_TEFF", 20, **YES)], totals) == (
        "Total area sown (45 hectares) across all crops for Land ID 'plot-1' "
        "cannot be more than Total land area (25 hectares) in Cultivation.")
    sow([row("CROP_QUINOA", 5, **YES), row("CROP_TEFF", 20, **YES)], totals)


def test_other_lands_and_a_land_without_a_total_are_not_added_up():
    sow([row("CROP_QUINOA", 20, **NO), {**row("CROP_TEFF", 20, **NO), "land_id": "plot-2"}])
    sow([row("CROP_QUINOA", 25, **YES), row("CROP_TEFF", 20, **YES)], {"g2p_intake_form_cultivations": None})


def test_a_crop_is_not_compared_with_its_cultivated_area():
    # Cultivation recorded Quinoa on 5 ha; sowing 10 ha of it on the 25 ha plot is accepted.
    sow([row("CROP_QUINOA", 10, **NO), row("CROP_TEFF", 15, **NO)])
