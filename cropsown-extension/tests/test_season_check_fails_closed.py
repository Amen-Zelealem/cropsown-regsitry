"""The season check of a section fails closed: when it cannot decide, the row is refused.

A section compares its Season with the Production season of the Crop record. When the
Production season cannot be found, because there is none yet or because the read failed while
the platform supplied no session, the row is refused with a message the user can act on. A
mismatch that was found is refused too, and what the check refuses on Submit does not depend on
this read."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import (  # noqa: E402
    domain_validation_utils as utils,
)
from openg2p_registry_cropsown_extension.register_domain.services.crop_intake_service import (  # noqa: E402
    CropIntakeService,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_planning import (  # noqa: E402
    G2PRegisterDomainServicePlanning,
)

ROW = {"land_id": "L1", "commodity": "CROP_TEFF", "season": "SEASON_MEHER"}


def run(coro):
    return asyncio.run(coro)


def save_planning(row):
    run(G2PRegisterDomainServicePlanning().validate_domain_attributes([row], session=None))


class EmptyDatabase:
    """A session whose queries find nothing."""

    async def __aenter__(self):
        return SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(fetchone=lambda: None)))

    async def __aexit__(self, *exc):
        return False


def failing_session_maker():
    def maker():
        raise RuntimeError("database unavailable")
    return maker


NOT_FOUND = "could not be found. Enter the Production season in Farmer identity and save it first"
NOT_READ = "could not be checked just now. Wait a minute and try again"


def test_a_read_that_fails_without_a_session_is_refused():
    with patch("openg2p_fastapi_common.context.get_async_session_maker", failing_session_maker):
        with pytest.raises(G2PRegistryException, match=NOT_READ):
            run(utils.resolve_production_season({"submission_id": "s1"}, None))


def test_a_record_without_any_pointer_to_a_crop_record_is_refused():
    with pytest.raises(G2PRegistryException, match=NOT_FOUND):
        run(utils.resolve_production_season({"land_id": "L1"}, SimpleNamespace()))


def test_a_season_in_the_record_is_used_without_reading_the_database():
    assert run(utils.resolve_production_season({"production_season": "SEASON_BELG"}, None)) == "SEASON_BELG"


def test_a_section_is_refused_when_the_production_season_cannot_be_read():
    with patch("openg2p_fastapi_common.context.get_async_session_maker", failing_session_maker):
        with pytest.raises(G2PRegistryException, match=NOT_READ):
            save_planning({**ROW, "submission_id": "s1"})


def test_a_section_is_refused_when_there_is_no_production_season_yet():
    with patch.object(utils, "intake_session", EmptyDatabase):
        with pytest.raises(G2PRegistryException, match=NOT_FOUND):
            save_planning(ROW)


def test_a_section_with_another_season_than_the_production_season_is_refused():
    with pytest.raises(G2PRegistryException, match="does not match the Production season 'SEASON_BELG'"):
        save_planning({**ROW, "production_season": "SEASON_BELG"})


def test_a_found_production_season_is_compared_even_when_it_came_from_the_database():
    with patch.object(utils, "resolve_production_season", AsyncMock(return_value="SEASON_BELG")):
        with pytest.raises(G2PRegistryException, match="does not match the Production season"):
            save_planning(ROW)
    with patch.object(utils, "resolve_production_season", AsyncMock(return_value="SEASON_MEHER")):
        save_planning(ROW)


def test_a_cross_check_whose_read_fails_is_skipped_but_its_refusals_stand():
    async def refuses(*_):
        utils.validation_error("Season does not match")

    async def breaks(*_):
        raise RuntimeError("database unavailable")

    class Failing:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

    with patch.object(utils, "intake_session", Failing):
        run(utils.run_record_cross_validation(breaks, {"land_id": "L1"}, None))
        with pytest.raises(G2PRegistryException, match="Season does not match"):
            run(utils.run_record_cross_validation(refuses, {"land_id": "L1"}, None))


@pytest.mark.parametrize("year, season", [(None, "SEASON_MEHER"), ("2026", None), ("2026", "SEASON_UNKNOWN")])
def test_submit_refuses_a_blank_or_invalid_year_or_season_whatever_the_read_does(year, season):
    row = SimpleNamespace(crop_year=year, production_season=season)
    sections = [SimpleNamespace(section_mnemonic="cs_intake_season")]
    code, message = CropIntakeService._season_problem(row, sections)
    assert code == "SUBMISSION_INCOMPLETE" and message


def test_submit_accepts_a_complete_year_and_season():
    row = SimpleNamespace(crop_year="2026", production_season="SEASON_MEHER")
    sections = [SimpleNamespace(section_mnemonic="cs_intake_season")]
    assert CropIntakeService._season_problem(row, sections) is None
