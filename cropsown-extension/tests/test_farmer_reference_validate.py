"""The one Farmer check of the Crop registry: the Farmer ID must exist in the Farmer Registry.

Farmer ID (FR- plus 10 or 12 digits) is mandatory; a Fayda ID (FIN 12 / FAN 16 digits) is optional and,
when entered, must belong to the same farmer. Nothing here talks to a network: the lookup is replaced."""
import asyncio
from types import SimpleNamespace

import pytest

from openg2p_registry_cropsown_extension.farmer_reference import messages, profile
from openg2p_registry_cropsown_extension.farmer_reference.profile import FarmerReferenceError
from openg2p_registry_cropsown_extension.farmer_reference.validate import farmer_problem, issue_code

FARMER = "FR-0123456789"
FIN = "001234567890"
FAN = "0012345678901234"


class Lookup:
    def __init__(self, error=None, identity=None, delay=0):
        self.error, self.identity, self.delay, self.calls = error, identity, delay, []
        self.config = SimpleNamespace(timeout_seconds=0.05)

    async def lookup(self, farmer_id, uid=None, *, fin=None):
        self.calls.append((farmer_id, uid, fin))
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return SimpleNamespace(identity=self.identity)


def problem(record, lookup):
    return asyncio.run(farmer_problem(record, lookup))


def test_a_farmer_id_alone_is_looked_up_and_found():
    lookup = Lookup(identity={"farmer_id": FARMER})
    assert problem({"farmer_id": FARMER}, lookup) is None
    assert lookup.calls == [(FARMER, None, None)]


def test_the_fayda_id_is_passed_on_only_when_entered():
    lookup = Lookup()
    problem(SimpleNamespace(farmer_id=FARMER, fayda_fin=FIN, fayda_fan_id=None), lookup)
    problem({"farmer_id": FARMER, "fayda_fan_id": "0012 3456 7890 1234"}, lookup)
    assert lookup.calls == [(FARMER, None, FIN), (FARMER, FAN, None)]


def test_an_unknown_farmer_names_the_ids_and_what_to_do():
    code, text = problem({"farmer_id": FARMER, "fayda_fan_id": FAN}, Lookup(FarmerReferenceError("FARMER_REFERENCE_NOT_FOUND")))
    assert code == "FARMER_NOT_FOUND"
    assert text.startswith(f"No farmer with Farmer ID {FARMER} and FAN {FAN} is in the Farmer Registry")
    assert "register them in the Farmer Registry first" in text


def test_ids_of_different_farmers_are_a_mismatch():
    code, text = problem({"farmer_id": FARMER, "fayda_fin": FIN}, Lookup(FarmerReferenceError("FARMER_REFERENCE_IDENTITY_MISMATCH")))
    assert code == "FARMER_IDENTITY_MISMATCH"
    assert text.startswith("The Farmer ID and Fayda ID belong to different farmers in the Farmer Registry")


def test_a_farmer_not_yet_approved_is_not_found():
    code, text = problem({"farmer_id": FARMER}, Lookup(FarmerReferenceError("FARMER_REFERENCE_SOURCE_NOT_APPROVED")))
    assert code == "FARMER_NOT_FOUND" and "not approved yet" in text


@pytest.mark.parametrize("reason", [
    "FARMER_REFERENCE_LOOKUP_UNAVAILABLE", "FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED",
    "FARMER_REFERENCE_RESPONSE_SIGNATURE_INVALID", "FARMER_REFERENCE_RESPONSE_REJECTED"])
def test_an_unreachable_or_untrusted_registry_is_not_called_a_wrong_farmer(reason):
    code, text = problem({"farmer_id": FARMER}, Lookup(FarmerReferenceError(reason)))
    assert code == "LOOKUP_UNAVAILABLE" and "_" not in text


def test_a_signing_failure_is_answered_not_raised_and_not_leaked():
    code, text = problem({"farmer_id": FARMER}, Lookup(ValueError("bad key material")))
    assert code == "LOOKUP_UNAVAILABLE"
    assert text.startswith("The Farmer Registry could not be reached") and "bad key" not in text


def test_a_lookup_that_never_answers_is_cut_off():
    code, _ = problem({"farmer_id": FARMER}, Lookup(delay=5))
    assert code == "LOOKUP_UNAVAILABLE"


@pytest.mark.parametrize("record", [{}, {"farmer_id": ""}, {"farmer_id": None, "fayda_fin": FIN},
                                     {"farmer_id": "FR-12"}, {"farmer_id": FARMER, "fayda_fin": "123"}])
def test_a_missing_or_malformed_id_is_left_to_the_field_checks(record):
    lookup = Lookup()
    assert problem(record, lookup) is None
    assert lookup.calls == []


def test_every_refusal_the_lookup_can_raise_has_a_sentence():
    for code in ("FARMER_REFERENCE_NOT_FOUND", "FARMER_REFERENCE_IDENTITY_MISMATCH", "FARMER_REFERENCE_SOURCE_NOT_APPROVED",
                 "FARMER_REFERENCE_LOOKUP_UNAVAILABLE", "FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED",
                 "FARMER_REFERENCE_INVALID_FARMER_ID", "FARMER_REFERENCE_FARMER_ID_REQUIRED"):
        assert code in messages.MESSAGES
        sentence = messages.explain(code, {"farmer_id": FARMER})
        assert "_" not in sentence and sentence[0].isupper()
    assert issue_code("FARMER_REFERENCE_SOMETHING_ELSE") == "FARMER_NOT_FOUND"
    assert profile.FarmerReferenceError("x").args == ("x",)


def test_an_unlisted_code_is_reported_with_its_reference():
    assert "FARMER_REFERENCE_NEW_ONE" in messages.explain("FARMER_REFERENCE_NEW_ONE")
    assert messages.explain("Enter the Farmer ID") == "Enter the Farmer ID"
