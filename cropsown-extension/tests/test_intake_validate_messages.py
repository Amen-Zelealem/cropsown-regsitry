"""A code that is not on its list is refused, and Validate says what Submit says."""
import asyncio
import importlib
import os
import re
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
from openg2p_fastapi_common.context import component_registry
from openg2p_registry_core.services import g2p_attribute_value_validator as core

rules = importlib.import_module(PACKAGE + ".register_domain.services.field_rules")
required_intake = importlib.import_module(PACKAGE + ".required_intake")
intake = importlib.import_module(PACKAGE + ".register_domain.services.crop_intake_service")
attribute_messages = importlib.import_module(PACKAGE + ".register_domain.services.attribute_messages")
from openg2p_registry_core.errors import G2PRegistryException


def run(coro):
    return asyncio.run(coro)


# A. unknown codes -----------------------------------------------------------------
def test_a_crop_code_that_is_not_on_the_list_is_refused(monkeypatch):
    monkeypatch.setattr(core.G2PAttributeValueValidator, "enabled", property(lambda self: True))
    monkeypatch.setattr(core.G2PAttributeValueValidator, "_load", AsyncMock(
        return_value={"CROP_COMMODITY": {"CROP_MAIZE", "CROP_TEFF"}, "CROP_SEASON": {"SEASON_MEHER"}}))
    validator = core.G2PAttributeValueValidator()
    field_map = {"commodity": "CROP_COMMODITY", "production_season": "CROP_SEASON"}
    with pytest.raises(G2PRegistryException) as caught:
        run(validator.validate_records([{"commodity": "CROP_NOT_REAL"}], field_map=field_map))
    assert "commodity='CROP_NOT_REAL' is not a value of CROP_COMMODITY" in caught.value.message
    run(validator.validate_records([{"commodity": "CROP_MAIZE", "production_season": "SEASON_MEHER"}], field_map=field_map))


@pytest.mark.parametrize("field, listed", [
    ("soil_fertility_type", "SOIL_FERTILITY"),
    ("ownership_type", "LAND_OWNERSHIP_TYPE"),
])
def test_land_words_pass_on_a_form_row_and_are_checked_on_an_ingested_one(field, listed, monkeypatch):
    monkeypatch.setattr(core.G2PAttributeValueValidator, "enabled", property(lambda self: True))
    monkeypatch.setattr(core.G2PAttributeValueValidator, "_load", AsyncMock(return_value={listed: {"LISTED"}}))
    registered = component_registry[:]
    try:
        validator = attribute_messages.install_attribute_messages()
        asyncio.run(validator.validate_records([{field: "Any word"}], field_map={field: listed}))
        with pytest.raises(G2PRegistryException):
            asyncio.run(validator.validate_records(
                [{field: "Any word", "sync_id": "INGESTED"}], field_map={field: listed}))
    finally:
        component_registry[:] = registered


# B. Validate says what Submit says ---------------------------------------------------
class _Base:
    async def validate_submission_for_approval_with_session(self, submission_id, session):
        return SimpleNamespace(issues=[], is_valid=True)


class _Service(required_intake.RequiredFieldsMixin, _Base):
    def __init__(self, problems):
        self.problems = problems

    async def _required_on_finalize(self, submission_id, session):
        return self.problems


def test_validate_reports_what_submit_would_refuse_as_sentences():
    service = _Service(["Crop planning details, row 1: fill in Season, Crop", "Land: add at least one row"])
    result = run(service.validate_submission_for_approval_with_session("s", None))
    assert not result.is_valid
    assert [i.message for i in result.issues] == [
        "Crop planning details, row 1: fill in Season, Crop.", "Land: add at least one row."]


def test_validate_is_valid_for_a_complete_form():
    result = run(_Service([]).validate_submission_for_approval_with_session("s", None))
    assert result.is_valid and result.issues == []


def _crop_service(row=object(), sections=()):
    """The Crop intake service with its root-row read replaced."""
    service = object.__new__(intake.CropIntakeService)
    service._crop_root = AsyncMock(return_value=(row, list(sections)))
    return service


def _validate(service, base):
    with patch.object(required_intake.RequiredFieldsMixin, "validate_submission_for_approval_with_session",
                      AsyncMock(return_value=base)):
        return run(service.validate_submission_for_approval_with_session("s", None))


def test_validate_is_valid_for_a_complete_crop_record():
    service = _crop_service()
    with patch.object(intake.CropIntakeService, "_season_problem", return_value=None):
        result = _validate(service, SimpleNamespace(issues=[], is_valid=True))
    assert result.is_valid and result.issues == []


def test_a_form_that_is_not_crop_sown_passes_without_a_farmer_check():
    service = _crop_service()
    service._crop_root = AsyncMock(return_value=(None, None))
    result = _validate(service, SimpleNamespace(issues=[], is_valid=True))
    assert result.is_valid


def test_submit_without_a_farmer_id_or_a_fan_is_refused_with_the_format_of_the_id():
    row = SimpleNamespace(farmer_id=None, fayda_fan_id=None)
    service = _crop_service(row)
    service.ensure_form_complete = AsyncMock()
    with patch.object(intake, "farmer_gate", AsyncMock()) as gate, pytest.raises(G2PRegistryException) as caught:
        run(service.finalize_submission_with_session("s", None, bearer_token="t"))
    assert caught.value.message == "Enter either the Farmer ID (FR- followed by 10 digits) or the 16-digit FAN"
    gate.assert_not_awaited()
