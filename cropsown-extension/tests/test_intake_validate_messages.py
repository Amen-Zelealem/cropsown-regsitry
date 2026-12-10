"""Plain messages for a code that is not on its list, and Validate that says what Submit says."""
import asyncio
import importlib
import json
import os
import re
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
messages = importlib.import_module(PACKAGE + ".register_domain.services.attribute_messages")
rules = importlib.import_module(PACKAGE + ".register_domain.services.field_rules")
required_intake = importlib.import_module(PACKAGE + ".required_intake")
intake = importlib.import_module(PACKAGE + ".register_domain.services.crop_intake_service")
from openg2p_registry_core.errors import G2PRegistryException

META = Path(importlib.import_module(PACKAGE).__file__).parent / "meta_data"


def run(coro):
    return asyncio.run(coro)


# A. unknown codes -----------------------------------------------------------------
CROP = "record 0: commodity='CROP_NOT_REAL' is not a value of CROP_COMMODITY (permitted: CROP_MAIZE, CROP_TEFF)"
SEASON = "record 0: production_season='NOT_A_SEASON' is not a value of CROP_SEASON (permitted: SEASON_BELG, SEASON_MEHER)"


def test_an_unknown_crop_says_choose_a_crop_without_codes():
    assert messages.reword(CROP) == "Crop: choose a crop from the list."


def test_an_unknown_season_says_choose_a_season_without_codes():
    assert messages.reword(SEASON) == "Production season: choose a season from the list."
    assert messages.reword(SEASON.replace("production_season", "season")) == "Season: choose a season from the list."


def _master_data_fields():
    found = set()
    text = (META / "register-metadata" / "g2p_register_sections.sql").read_text(encoding="utf-8")
    for blob in re.findall(r"'(\{.*?\})'(?=,|\))", text, re.S):
        try:
            schema = json.loads(blob.replace("''", "'"))
        except ValueError:
            continue
        stack = [schema]
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack.extend(node)
            elif isinstance(node, dict):
                source = node.get("widget-data-source")
                params = source.get("params") if isinstance(source, dict) else None
                if isinstance(params, dict) and params.get("attribute_id"):
                    found.add(node.get("column-key") or (node.get("widget-data-path") or "").rsplit(".", 1)[-1])
                stack.extend(node.values())
    return found


def test_every_master_data_field_on_the_forms_has_a_label_and_a_noun():
    found = _master_data_fields()
    assert len(found) >= 20
    assert sorted(found - set(messages.FIELDS)) == []
    for field in found:
        label, noun = messages.FIELDS[field]
        assert "_" not in label and label[0].isupper() and noun
        raw = f"record 0: {field}='x' is not a value of LIST (permitted: A, B)"
        assert messages.reword(raw) == f"{label}: choose {noun} from the list."


def test_several_rows_with_the_same_mistake_say_it_once_and_other_text_is_kept():
    raw = CROP + "; " + CROP.replace("record 0", "record 3") + "; Something else"
    assert messages.reword(raw) == "Crop: choose a crop from the list. Something else"


def test_the_wording_comes_from_the_registry_translation_when_it_has_one():
    assert messages.reword(CROP, {"validation_code_choice": "{label}: pick {noun}."}) == "Crop: pick a crop."
    assert messages.reword(CROP, {"validation_code_choice": "{broken}"}) == "Crop: choose a crop from the list."


def test_a_message_that_is_not_about_a_list_is_unchanged():
    assert messages.reword("Planned area must be greater than zero.") == "Planned area must be greater than zero."


def test_the_translation_is_seeded_without_replacing_other_keys():
    sql = (META / "zz-oan" / "87_code_choice_message.sql").read_text(encoding="utf-8")
    assert '"validation_code_choice": "{label}: choose {noun} from the list."' in sql
    assert sql.index("validation_code_choice") < sql.index('COALESCE("domain_translation"') and "\r" not in sql


def test_the_installed_validator_rewords_what_core_refuses(monkeypatch):
    core = importlib.import_module("openg2p_registry_core.services.g2p_attribute_value_validator")
    monkeypatch.setattr(core.G2PAttributeValueValidator, "enabled", property(lambda self: True))
    monkeypatch.setattr(core.G2PAttributeValueValidator, "_load", AsyncMock(
        return_value={"CROP_COMMODITY": {"CROP_MAIZE", "CROP_TEFF"}, "CROP_SEASON": {"SEASON_MEHER"}}))
    monkeypatch.setattr(rules, "_translations", AsyncMock(return_value={}))
    validator = messages.install_attribute_messages()
    field_map = {"commodity": "CROP_COMMODITY", "production_season": "CROP_SEASON"}
    with pytest.raises(G2PRegistryException) as caught:
        run(validator.validate_records([{"commodity": "CROP_NOT_REAL", "production_season": "X"}], field_map=field_map))
    assert caught.value.message == "Crop: choose a crop from the list. Production season: choose a season from the list."
    run(validator.validate_records([{"commodity": "CROP_MAIZE", "production_season": "SEASON_MEHER"}], field_map=field_map))
    assert messages.install_attribute_messages() is validator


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


def _crop_service(problem, row=object(), sections=()):
    """The Crop intake service with its Farmer lookup and root-row read replaced."""
    service = object.__new__(intake.CropIntakeService)
    service._crop_root = AsyncMock(return_value=(row, list(sections)))
    patcher = patch.object(intake, "farmer_problem", AsyncMock(return_value=problem))
    return service, patcher


def _validate(service, base):
    with patch.object(required_intake.RequiredFieldsMixin, "validate_submission_for_approval_with_session",
                      AsyncMock(return_value=base)):
        return run(service.validate_submission_for_approval_with_session("s", None))


def test_validate_reports_a_farmer_who_cannot_be_found():
    service, patcher = _crop_service(("FARMER_NOT_FOUND", "No farmer with Farmer ID FR-000000000001 is in the Farmer Registry"))
    with patcher:
        result = _validate(service, SimpleNamespace(issues=[], is_valid=True))
    assert not result.is_valid
    assert result.issues[0].code == "FARMER_NOT_FOUND"
    assert result.issues[0].message == "No farmer with Farmer ID FR-000000000001 is in the Farmer Registry."


def test_validate_is_valid_when_the_farmer_checks_out():
    service, patcher = _crop_service(None)
    with patcher:
        result = _validate(service, SimpleNamespace(issues=[], is_valid=True))
    assert result.is_valid and result.issues == []


def test_an_incomplete_draft_with_an_unknown_farmer_reports_both():
    service, patcher = _crop_service(("FARMER_NOT_FOUND", "No farmer with Farmer ID FR-000000000001 is in the Farmer Registry"))
    issues = [SimpleNamespace(code="SUBMISSION_INCOMPLETE", message="Planning: add at least one row.")]
    with patcher:
        result = _validate(service, SimpleNamespace(issues=issues, is_valid=False))
    assert [i.code for i in result.issues] == ["SUBMISSION_INCOMPLETE", "FARMER_NOT_FOUND"]


def test_a_form_that_is_not_crop_sown_is_not_looked_up():
    service, patcher = _crop_service(("FARMER_NOT_FOUND", "x"))
    service._crop_root = AsyncMock(return_value=(None, None))
    with patcher as lookup:
        result = _validate(service, SimpleNamespace(issues=[], is_valid=True))
    assert result.is_valid
    lookup.assert_not_awaited()


def test_submit_refuses_a_farmer_who_cannot_be_found():
    row = SimpleNamespace(farmer_id="FR-123456789012", fayda_fin=None, fayda_fan_id=None)
    service, patcher = _crop_service(("FARMER_NOT_FOUND", "No farmer with Farmer ID FR-123456789012 is in the Farmer Registry."), row)
    service.ensure_form_complete = AsyncMock()
    with patcher, pytest.raises(G2PRegistryException) as caught:
        run(service.finalize_submission_with_session("s", None, bearer_token="t"))
    assert caught.value.message.startswith("No farmer with Farmer ID FR-123456789012")


def test_submit_without_a_farmer_id_is_refused_with_the_format_of_the_id():
    row = SimpleNamespace(farmer_id=None, fayda_fin="001234567890", fayda_fan_id=None)
    service, patcher = _crop_service(None, row)
    service.ensure_form_complete = AsyncMock()
    with patcher as lookup, pytest.raises(G2PRegistryException) as caught:
        run(service.finalize_submission_with_session("s", None, bearer_token="t"))
    assert "FR- followed by 10 or 12 digits" in caught.value.message
    lookup.assert_not_awaited()
