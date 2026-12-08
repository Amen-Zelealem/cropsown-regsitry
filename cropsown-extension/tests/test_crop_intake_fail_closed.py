"""Validate and Submit of a Crop Sown intake never skip the Farmer and season checks.

A Crop Sown submission without exactly one root row is refused (Submit) or reported (Validate), not
passed unchecked; only other registers are skipped. Blank and malformed Farmer IDs are refused at Submit."""
import asyncio
import importlib
import os
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
intake = importlib.import_module(PACKAGE + ".register_domain.services.crop_intake_service")
required_intake = importlib.import_module(PACKAGE + ".required_intake")
from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

GOOD = "FR-0123456789"


def run(coro):
    return asyncio.run(coro)


class Rows:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def all(self):
        return self.rows


def service(rows, mnemonic="CropSown"):
    svc = object.__new__(intake.CropIntakeService)
    svc._get_submission_or_error = AsyncMock(return_value=SimpleNamespace(register_id="r", form_id="f"))
    svc._get_register_definition = AsyncMock(return_value=SimpleNamespace(register_mnemonic=mnemonic))
    svc._get_form_sections = AsyncMock(return_value=[SimpleNamespace(section_mnemonic="cs_intake_season")])
    svc.ensure_form_complete = AsyncMock()
    session = SimpleNamespace(execute=AsyncMock(return_value=Rows(rows)), flush=AsyncMock())
    return svc, session


def row(farmer_id=GOOD, **changes):
    values = dict(farmer_id=farmer_id, fayda_fin=None, fayda_fan_id=None,
                  crop_year=str(date.today().year), production_season="SEASON_MEHER")
    values.update(changes)
    return SimpleNamespace(**values)


def submit(svc, session):
    with patch.object(intake.G2PIntakeFormDataService, "finalize_submission_with_session",
                      AsyncMock(return_value="finalised")) as platform:
        result = run(svc.finalize_submission_with_session("s", session, bearer_token="t"))
    return result, platform


def validate(svc, session):
    base = SimpleNamespace(issues=[], is_valid=True)
    with patch.object(required_intake.RequiredFieldsMixin, "validate_submission_for_approval_with_session",
                      AsyncMock(return_value=base)):
        return run(svc.validate_submission_for_approval_with_session("s", session))


@pytest.mark.parametrize("rows", [[], [row(), row()]], ids=["no rows", "two rows"])
def test_submit_refuses_a_crop_sown_submission_without_exactly_one_row(rows):
    svc, session = service(rows)
    with patch.object(intake, "farmer_problem", AsyncMock(return_value=None)) as lookup:
        with pytest.raises(G2PRegistryException) as caught:
            submit(svc, session)
    assert "exactly one crop record" in caught.value.message
    lookup.assert_not_awaited()


@pytest.mark.parametrize("rows", [[], [row(), row()]], ids=["no rows", "two rows"])
def test_validate_reports_a_crop_sown_submission_without_exactly_one_row(rows):
    svc, session = service(rows)
    with patch.object(intake, "farmer_problem", AsyncMock(return_value=None)):
        result = validate(svc, session)
    assert not result.is_valid
    assert [issue.code for issue in result.issues] == ["CROPSOWN_INTAKE_ROW_REQUIRED"]


@pytest.mark.parametrize("farmer_id", [None, "", "   ", "FR-12", "fr-0123456789", "FR-0123456789X", "1234567890"])
def test_submit_refuses_a_blank_or_malformed_farmer_id(farmer_id):
    svc, session = service([row(farmer_id)])
    with patch.object(intake, "farmer_problem", AsyncMock(return_value=None)):
        with pytest.raises(G2PRegistryException) as caught:
            submit(svc, session)
    assert "Farmer ID" in caught.value.message and "_" not in caught.value.message.replace("Farmer_", "")


def test_submit_refuses_an_unknown_farmer():
    svc, session = service([row()])
    problem = ("FARMER_NOT_FOUND", "No farmer with Farmer ID FR-0123456789 is in the Farmer Registry.")
    with patch.object(intake, "farmer_problem", AsyncMock(return_value=problem)):
        with pytest.raises(G2PRegistryException) as caught:
            submit(svc, session)
    assert caught.value.message.startswith("No farmer with Farmer ID FR-0123456789")


def test_submit_of_one_good_row_reaches_the_platform_after_the_checks():
    svc, session = service([row()])
    with patch.object(intake, "farmer_problem", AsyncMock(return_value=None)) as lookup:
        result, platform = submit(svc, session)
    assert result == "finalised"
    lookup.assert_awaited_once()
    platform.assert_awaited_once()


def test_validate_of_one_good_row_is_valid():
    svc, session = service([row()])
    with patch.object(intake, "farmer_problem", AsyncMock(return_value=None)):
        result = validate(svc, session)
    assert result.is_valid and result.issues == []


def test_another_register_is_skipped_and_never_looked_up():
    svc, session = service([], mnemonic="Planning")
    with patch.object(intake, "farmer_problem", AsyncMock(return_value=("X", "never"))) as lookup:
        result, platform = submit(svc, session)
        assert result == "finalised"
        assert validate(svc, session).is_valid
    lookup.assert_not_awaited()
    session.execute.assert_not_awaited()
