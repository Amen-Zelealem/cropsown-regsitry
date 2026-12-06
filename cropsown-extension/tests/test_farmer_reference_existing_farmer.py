"""A farmer already in this registry: the refusal names the real cause.

One farmer holding the Fayda ID under another Farmer ID is not a duplicate;
the submitter is told what differs instead of being told to resolve one.
"""
import importlib
import os
from types import SimpleNamespace

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
onboarding = importlib.import_module(PACKAGE + ".farmer_reference.onboarding")
messages = importlib.import_module(PACKAGE + ".farmer_reference.messages")

FARMER_ID = "FR-8953109758"
FIN = "174568089357"


def farmer(farmer_id=FARMER_ID, fin=FIN, status="ACTIVE", approved=True):
    return SimpleNamespace(internal_record_id="local-1", farmer_id=farmer_id, fayda_fin=fin, fayda_fan_id=None,
                           record_status=status, last_approved_at="2026-10-30" if approved else None,
                           last_approved_by="Approver" if approved else None)


def refusal(*rows):
    return onboarding.existing_farmer_refusal(list(rows), FARMER_ID, FIN)


def test_one_active_approved_farmer_with_the_exact_pair_is_adopted():
    assert refusal(farmer()) is None


def test_same_fayda_id_under_an_older_farmer_id_is_not_called_a_duplicate():
    code = refusal(farmer(farmer_id="FR-651535936239"))
    assert code == "FARMER_REFERENCE_EXISTING_FARMER_ID_DIFFERS"
    text = messages.explain(code, {"farmer_id": FARMER_ID, "fayda_fin": FIN})
    assert "more than one" not in text and "duplicate" not in text
    assert "different Farmer ID than Farmer ID FR-8953109758 and FIN 174568089357" in text


def test_same_farmer_id_under_another_fayda_id():
    assert refusal(farmer(fin="305974799421")) == "FARMER_REFERENCE_EXISTING_FAYDA_ID_DIFFERS"


def test_inactive_or_unapproved_farmer_is_named_as_such():
    assert refusal(farmer(status="INACTIVE")) == "FARMER_REFERENCE_EXISTING_FARMER_NOT_APPROVED"
    assert refusal(farmer(approved=False)) == "FARMER_REFERENCE_EXISTING_FARMER_NOT_APPROVED"


def test_two_farmers_matching_is_still_the_duplicate_refusal():
    code = refusal(farmer(), farmer(farmer_id="FR-651535936239"))
    assert code == "FARMER_REFERENCE_EXISTING_IDENTITY_AMBIGUOUS"
    assert "more than one farmer" in messages.explain(code, {"farmer_id": FARMER_ID})


def test_a_worker_holds_every_existing_farmer_refusal_instead_of_retrying():
    source = open(onboarding.__file__.replace("onboarding.py", "pending.py"), encoding="utf-8").read()
    for code in ("EXISTING_IDENTITY_AMBIGUOUS", "EXISTING_FARMER_ID_DIFFERS", "EXISTING_FAYDA_ID_DIFFERS",
                 "EXISTING_FARMER_NOT_APPROVED"):
        assert f'"FARMER_REFERENCE_{code}"' in source
