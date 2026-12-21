"""The signed Farmer Registry lookup: the request it builds and how it verifies the answer."""
import asyncio
import base64
import copy
import json
from datetime import datetime, timezone

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from openg2p_registry_cropsown_extension.farmer_reference import configuration
from openg2p_registry_cropsown_extension.farmer_reference.lookup import (
    FarmerLookup, LookupConfig, canonical, detached_sign)
from openg2p_registry_cropsown_extension.farmer_reference.profile import FarmerReferenceError

FARMER, FIN, FAN = "FR-0123456789", "001234567890", "0012345678901234"


def _pem(key):
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption()).decode()


CROP_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
SOURCE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
SOURCE_PUBLIC = SOURCE_KEY.public_key().public_bytes(
    serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
NOW = datetime.now(timezone.utc)


def lookup():
    return FarmerLookup(LookupConfig(
        url="https://farmer.invalid/dci/registry/sync/search", sender_id="crop", source_id="farmer-registry",
        signing_key=_pem(CROP_KEY), signing_kid="crop-kid", source_public_key=SOURCE_PUBLIC, source_kid="farmer-kid",
        consent_audience="farmer", consent_controller="crop", consent_purpose="check",
        consent_scopes=("farmer.read",)))


def record(**changes):
    """The Farmer Registry's record: its "farmer_reference" block, plus the personal-details block."""
    block = {"source_record_id": "uuid-1", "farmer_id": FARMER, "fin": FIN, "fan": None,
             "approved_at": "2026-10-01T00:00:00Z", "record_status": "ACTIVE"}
    block.update(changes)
    return {"farmer_personal_details": {}, "farmer_reference": block}


def answer(request, records, *, status="succ", key=SOURCE_KEY, kid="farmer-kid", mutate=None):
    header = {"version": "1.0.0", "message_id": request["header"]["message_id"], "message_ts": NOW.isoformat(),
              "action": "search", "status": status, "sender_id": "farmer-registry", "receiver_id": "crop",
              "is_msg_encrypted": False, "meta": {"signature_validation": "enabled", "consent_enforcement": "enabled"}}
    message = {"transaction_id": request["message"]["transaction_id"], "search_response": [{
        "reference_id": request["message"]["search_request"][0]["reference_id"], "status": "succ",
        "data": {"reg_records": records}}]}
    if mutate:
        mutate(header, message)
    signature = detached_sign(canonical({"header": header, "message": message}), _pem(key), "RS256", kid)
    return {"signature": signature, "header": header, "message": message}


def verify(farmer_id=FARMER, uid=None, fin=None, records=None, **kwargs):
    client = lookup()
    request = client.build_request(farmer_id, uid, fin=fin)
    return client.verify_response(answer(request, [record()] if records is None else records, **kwargs),
                                  request, farmer_id, uid, fin=fin)


# --- the request -----------------------------------------------------------------
def criteria(request):
    return request["message"]["search_request"][0]["search_criteria"]


def consent(request):
    token = criteria(request)["authorize"]["consent_jws"]
    return json.loads(jwt.api_jws.PyJWS().decode(token, CROP_KEY.public_key(), algorithms=["RS256"]))


def test_a_farmer_id_is_searched_as_an_expression_on_the_farmer_id():
    request = lookup().build_request(FARMER)
    assert criteria(request)["query_type"] == "expression"
    assert criteria(request)["query"] == {"type": "expression", "value": {"expression": {"query": {
        "functional_record_id": {"$eq": FARMER}, "record_status": {"$in": ["ACTIVE", "INACTIVE"]}}}}}
    assert consent(request)["subject_id"] == {"type": "farmer_id", "value": FARMER}


def test_an_active_only_request_filters_for_active_status():
    request = lookup().build_request(FARMER, statuses=("ACTIVE",))
    assert criteria(request)["query"] == {"type": "expression", "value": {"expression": {"query": {
        "functional_record_id": {"$eq": FARMER}, "record_status": {"$eq": "ACTIVE"}}}}}


def test_a_fayda_id_entered_with_the_farmer_id_does_not_change_the_query():
    plain = criteria(lookup().build_request(FARMER))["query"]
    assert criteria(lookup().build_request(FARMER, FAN))["query"] == plain
    assert criteria(lookup().build_request(FARMER, fin=FIN))["query"] == plain


def test_the_request_is_signed_with_the_crop_key_and_carries_a_signed_consent():
    request = lookup().build_request(FARMER)
    protected = request["signature"].split("..")[0]
    assert json.loads(base64.urlsafe_b64decode(protected + "=" * (-len(protected) % 4)))["kid"] == "crop-kid"
    assert jwt.get_unverified_header(criteria(request)["authorize"]["consent_jws"])["kid"] == "crop-kid"
    assert request["header"]["receiver_id"] == "farmer-registry" and request["header"]["action"] == "search"
    assert consent(request)["data_scopes"] == ["farmer.read"]


def test_a_fayda_id_alone_is_an_expression_query_on_that_id():
    request = lookup().build_request(None, FAN)
    assert criteria(request)["query_type"] == "expression"
    query = criteria(request)["query"]["value"]["expression"]["query"]
    assert query == {"foundational_id": {"$eq": FAN}, "record_status": {"$in": ["ACTIVE", "INACTIVE"]}}
    assert consent(request)["subject_id"] == {"type": "fayda_fan_id", "value": FAN}


def test_no_id_at_all_builds_no_request():
    with pytest.raises(FarmerReferenceError):
        lookup().build_request(None)


# --- the answer ------------------------------------------------------------------
def test_a_signed_answer_for_the_farmer_id_is_accepted():
    found = verify()
    assert found.identity["farmer_id"] == FARMER and found.identity["fayda_fin"] == FIN
    assert found.source_system == "farmer-registry" and found.source_record_id == "uuid-1"


def test_a_fayda_id_entered_must_be_the_farmers():
    assert verify(fin=FIN).identity["farmer_id"] == FARMER
    with pytest.raises(FarmerReferenceError, match="IDENTITY_MISMATCH"):
        verify(fin="009999999999")


def test_a_fan_is_checked_too():
    records = [record(fin=None, fan=FAN)]
    assert verify(uid=FAN, records=records).identity["fayda_fan_id"] == FAN
    with pytest.raises(FarmerReferenceError, match="IDENTITY_MISMATCH"):
        verify(uid="9999999999999999", records=records)


def test_a_record_of_another_farmer_is_a_mismatch():
    with pytest.raises(FarmerReferenceError, match="IDENTITY_MISMATCH"):
        verify(records=[record(farmer_id="FR-0000000001")])


def test_no_record_means_the_farmer_is_not_found():
    with pytest.raises(FarmerReferenceError, match="NOT_FOUND"):
        verify(records=[])


def test_two_records_are_refused():
    with pytest.raises(FarmerReferenceError, match="RESPONSE_REJECTED"):
        verify(records=[record(), record()])


def test_an_inactive_farmer_is_reported_inactive():
    with pytest.raises(FarmerReferenceError, match="SOURCE_INACTIVE"):
        verify(records=[record(record_status="INACTIVE")])
    with pytest.raises(FarmerReferenceError, match="SOURCE_INACTIVE"):
        verify(fin=FIN, records=[record(record_status="INACTIVE", fin=None, fan=None)])


def test_an_unapproved_farmer_is_not_approved():
    with pytest.raises(FarmerReferenceError, match="SOURCE_NOT_APPROVED"):
        verify(records=[record(record_status="DRAFT")])


def test_an_answer_signed_by_another_key_is_refused():
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(FarmerReferenceError, match="SIGNATURE_INVALID"):
        verify(key=other)
    with pytest.raises(FarmerReferenceError, match="SIGNATURE_INVALID"):
        verify(kid="someone-else")


def test_an_answer_without_signature_bytes_is_refused():
    client = lookup()
    request = client.build_request(FARMER)
    body = answer(request, [record()])
    body["signature"] = body["signature"].rsplit(".", 1)[0] + "."
    with pytest.raises(FarmerReferenceError, match="SIGNATURE_INVALID"):
        client.verify_response(body, request, FARMER, None)


def test_an_answer_changed_after_signing_is_refused():
    client = lookup()
    request = client.build_request(FARMER)
    body = answer(request, [record()])
    tampered = copy.deepcopy(body)
    tampered["message"]["search_response"][0]["data"]["reg_records"][0]["farmer_reference"]["farmer_id"] = "FR-0000000001"
    with pytest.raises(FarmerReferenceError, match="SIGNATURE_INVALID"):
        client.verify_response(tampered, request, FARMER, None)


def test_an_answer_to_another_request_is_refused():
    client = lookup()
    request, other = client.build_request(FARMER), client.build_request(FARMER)
    with pytest.raises(FarmerReferenceError, match="RESPONSE_REJECTED"):
        client.verify_response(answer(other, [record()]), request, FARMER, None)


def test_a_failed_status_and_a_disabled_consent_check_are_refused():
    with pytest.raises(FarmerReferenceError, match="RESPONSE_REJECTED"):
        verify(status="rjct")
    with pytest.raises(FarmerReferenceError, match="RESPONSE_REJECTED"):
        verify(mutate=lambda header, message: header["meta"].update(consent_enforcement="disabled"))


# --- configuration and resolving -------------------------------------------------
def test_unset_configuration_is_reported_as_not_configured(monkeypatch):
    monkeypatch.delenv("REGISTRY_FARMER_REFERENCE_DCI_URL", raising=False)
    with pytest.raises(FarmerReferenceError, match="CONFIGURATION_REQUIRED"):
        configuration.configured_lookup()


def test_the_lookup_is_built_from_settings_with_the_public_key_inline(monkeypatch, tmp_path):
    key = tmp_path / "signing.pem"
    key.write_text(_pem(CROP_KEY))
    for name, value in {"DCI_URL": "http://farmer.invalid/dci/registry/sync/search", "SENDER_ID": "crop",
                        "SOURCE_ID": "farmer-registry", "SIGNING_KEY_FILE": str(key), "SIGNING_KID": "crop-kid",
                        "SOURCE_PUBLIC_KEY": SOURCE_PUBLIC, "SOURCE_KID": "farmer-kid", "CONSENT_AUDIENCE": "farmer",
                        "CONSENT_CONTROLLER": "crop", "CONSENT_PURPOSE": "check",
                        "CONSENT_SCOPES": "farmer.read, farmer.fayda"}.items():
        monkeypatch.setenv("REGISTRY_FARMER_REFERENCE_" + name, value)
    client = configuration.configured_lookup()
    assert client.config.consent_scopes == ("farmer.read", "farmer.fayda")
    assert client.config.source_public_key == SOURCE_PUBLIC.strip()
