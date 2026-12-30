"""The planned date lies between the start and the end of the row's season, year included, as the dates of the
later stages do. A row without season dates (ODK, file import) is still compared by month and day."""
import asyncio
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import domain_validation_utils as utils  # noqa: E402
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_planning import (  # noqa: E402
    G2PRegisterDomainServicePlanning,
)

MEHER = {"start_gc": "2026-06-01", "end_gc": "2026-11-30"}
OVER_NEW_YEAR = {"start_gc": "2026-11-01", "end_gc": "2027-02-28"}
MONTHS_ONLY = {"start_month": 6, "start_day": 1, "end_month": 11, "end_day": 30}
BETWEEN = "Planned date must be between Start date and End date."
OUTSIDE = "Planned date is outside the season dates of this record"


def save(planned_date, season, **stored):
    row = {"land_id": "L1", "commodity": "CROP_TEFF", "season": "SEASON_MEHER", "planned_date": planned_date, **season, **stored}
    with patch.object(utils, "resolve_production_season", AsyncMock(return_value="SEASON_MEHER")), \
            patch("openg2p_registry_cropsown_extension.register_domain.services.field_rules.validate_record_fields", AsyncMock()):
        asyncio.run(G2PRegisterDomainServicePlanning().validate_domain_attributes([row], session=None))


@pytest.mark.parametrize("season,day", [
    (MEHER, "2026-06-01"), (MEHER, "2026-08-15"), (MEHER, "2026-11-30"), (MEHER, None), (MEHER, ""),
    (OVER_NEW_YEAR, "2026-11-01"), (OVER_NEW_YEAR, "2026-12-31"), (OVER_NEW_YEAR, "2027-01-01"), (OVER_NEW_YEAR, "2027-02-28"),
    (MONTHS_ONLY, "2026-08-15"), ({}, "2026-08-15"),
])
def test_a_date_inside_the_season_is_accepted(season, day):
    save(day, season)


@pytest.mark.parametrize("season,day,message", [
    (MEHER, "1985-10-05", BETWEEN), (MEHER, "2025-08-15", BETWEEN), (MEHER, "2027-08-15", BETWEEN),
    (MEHER, "2026-05-31", OUTSIDE), (MEHER, "2026-12-01", OUTSIDE), (MEHER, "1990-01-15", OUTSIDE),
    (OVER_NEW_YEAR, "2026-01-15", BETWEEN), (OVER_NEW_YEAR, "2027-12-15", BETWEEN),
    (OVER_NEW_YEAR, "2026-10-31", OUTSIDE), (OVER_NEW_YEAR, "2027-03-01", OUTSIDE),
    (MONTHS_ONLY, "2026-01-15", OUTSIDE),
])
def test_a_date_outside_the_season_is_refused(season, day, message):
    with pytest.raises(G2PRegistryException) as error:
        save(day, season)
    assert error.value.message == message


def test_a_stored_plan_with_a_wrong_year_is_refused_until_the_date_is_corrected():
    stored = {"internal_record_id": "old-1", "planned_area": 1, "land_area": 2}
    with pytest.raises(G2PRegistryException) as error:
        save("1985-10-05", MEHER, **stored)
    assert error.value.message == BETWEEN
    save("2026-10-05", MEHER, **stored)
