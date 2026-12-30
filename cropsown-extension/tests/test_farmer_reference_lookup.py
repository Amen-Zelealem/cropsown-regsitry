"""The signed Farmer Registry lookup: the request it builds and how it verifies the answer."""
import base64
import copy
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jinja2 import Environment

from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services import g2p_cropsown_enricher_services as enricher
from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import (
    FarmerReferenceError, G2PFarmerRegistryEnricherService, canonical, detached_sign, intake_identity)

PACKAGE = Path(enricher.__file__).parents[2]

FARMER, FAN = "FR-0123456789", "0012345678901234"


def _pem(key):
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption()).decode()


CROP_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
SOURCE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
SOURCE_PUBLIC = SOURCE_KEY.public_key().public_bytes(
    serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
NOW = datetime.now(timezone.utc)


CONFIG = SimpleNamespace(
    dci_url="https://farmer.invalid/dci/registry/sync/search", sender_id="crop", source_id="farmer-registry",
    signing_key=_pem(CROP_KEY), signing_kid="crop-kid", source_public_key=SOURCE_PUBLIC, source_kid="farmer-kid",
    consent_audience="farmer", consent_controller="crop", consent_purpose="check", consent_scopes=["farmer.read"],
    algorithm="RS256", source_algorithm="RS256")


class Search:
    """The enricher's search with a fixed configuration."""
    service = G2PFarmerRegistryEnricherService()

    def build_request(self, farmer_id, fan=None):
        return self.service.build_request(CONFIG, intake_identity({"farmer_id": farmer_id, "fayda_fan_id": fan}))

    def verify_response(self, body, request, farmer_id, fan):
        return self.service.verify_response(CONFIG, body, request,
                                            intake_identity({"farmer_id": farmer_id, "fayda_fan_id": fan}))


lookup = Search


def record(**changes):
    """The Farmer Registry's record: its "farmer_reference" block, plus the personal-details block."""
    block = {"source_record_id": "uuid-1", "farmer_id": FARMER, "fan": FAN,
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


def verify(farmer_id=FARMER, uid=None, records=None, **kwargs):
    client = lookup()
    request = client.build_request(farmer_id, uid)
    return client.verify_response(answer(request, [record()] if records is None else records, **kwargs),
                                  request, farmer_id, uid)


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


def test_a_fan_entered_with_the_farmer_id_does_not_change_the_query():
    plain = criteria(lookup().build_request(FARMER))["query"]
    assert criteria(lookup().build_request(FARMER, FAN))["query"] == plain


def test_the_request_is_signed_with_the_crop_key_and_carries_a_signed_consent():
    request = lookup().build_request(FARMER)
    protected = request["signature"].split("..")[0]
    assert json.loads(base64.urlsafe_b64decode(protected + "=" * (-len(protected) % 4)))["kid"] == "crop-kid"
    assert jwt.get_unverified_header(criteria(request)["authorize"]["consent_jws"])["kid"] == "crop-kid"
    assert request["header"]["receiver_id"] == "farmer-registry" and request["header"]["action"] == "search"
    assert consent(request)["data_scopes"] == ["farmer.read"]


def test_a_fan_alone_is_an_expression_query_on_that_fan():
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
    assert found["farmer_id"] == FARMER and found["fan"] == FAN
    assert found["source_record_id"] == "uuid-1"


def test_a_fan_entered_must_be_the_farmers():
    assert verify(uid=FAN)["farmer_id"] == FARMER
    with pytest.raises(FarmerReferenceError, match="IDENTITY_MISMATCH"):
        verify(uid="9999999999999999")


def test_a_fan_alone_finds_the_farmer_id():
    found = verify(farmer_id=None, uid=FAN)
    assert found["farmer_id"] == FARMER and found["fan"] == FAN


def test_a_12_digit_number_is_not_looked_up():
    with pytest.raises(FarmerReferenceError, match="INVALID_UID"):
        lookup().build_request(None, "001234567890")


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
        verify(uid=FAN, records=[record(record_status="INACTIVE", fan=None)])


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


# --- configuration ---------------------------------------------------------------
SETTINGS = {"DCI_URL": "http://farmer.invalid/dci/registry/sync/search", "SENDER_ID": "crop",
            "SOURCE_ID": "farmer-registry", "SIGNING_KID": "crop-kid", "SOURCE_PUBLIC_KEY": SOURCE_PUBLIC,
            "SOURCE_KID": "farmer-kid", "CONSENT_AUDIENCE": "farmer", "CONSENT_CONTROLLER": "crop",
            "CONSENT_PURPOSE": "check", "CONSENT_SCOPES": "farmer.read, farmer.fayda"}


@pytest.fixture
def configured(monkeypatch, tmp_path):
    key = tmp_path / "signing.pem"
    key.write_text(_pem(CROP_KEY))
    for name, value in {**SETTINGS, "SIGNING_KEY_FILE": str(key)}.items():
        monkeypatch.setenv("REGISTRY_FARMER_REFERENCE_" + name, value)


def test_unset_configuration_is_reported_as_not_configured(monkeypatch):
    monkeypatch.delenv("REGISTRY_FARMER_REFERENCE_DCI_URL", raising=False)
    with pytest.raises(FarmerReferenceError, match="CONFIGURATION_REQUIRED"):
        enricher.search_config()


def test_the_search_is_built_from_settings_with_the_public_key_inline(configured):
    config = enricher.search_config()
    assert config.consent_scopes == ["farmer.read", "farmer.fayda"]
    assert config.source_public_key == SOURCE_PUBLIC.strip()


def test_an_unsafe_signature_algorithm_is_refused(configured, monkeypatch):
    monkeypatch.setenv("REGISTRY_FARMER_REFERENCE_SOURCE_ALGORITHM", "HS256")
    with pytest.raises(FarmerReferenceError, match="UNSAFE_SIGNATURE_ALGORITHM"):
        enricher.search_config()


# --- the enricher ----------------------------------------------------------------
NOTICE = {"event_id": "submit:FR-0123456789:202612220000", "farmer_id": FARMER,
          "event_type": "farmer-registry.farmer-profile.changed.v1"}


def farmer_registry(monkeypatch, respond):
    """httpx.Client answered by respond(request body) instead of the network."""
    sent, real = [], httpx.Client

    def handle(http_request):
        sent.append(json.loads(http_request.content))
        return respond(sent[-1])
    monkeypatch.setattr(enricher.httpx, "Client",
                        lambda **kwargs: real(transport=httpx.MockTransport(handle), **kwargs))
    return sent


def signed(records, **kwargs):
    return lambda request: httpx.Response(200, json=answer(request, records, **kwargs))


def test_a_notice_with_only_the_farmer_id_gets_the_details_and_fills_the_intake(configured, monkeypatch):
    sent = farmer_registry(monkeypatch, signed([record(first_name="Abebe", birth_date="1985-03-15")]))
    forged = {**NOTICE, "farmer_reference": {"farmer_id": FARMER, "first_name": "Forged"}}
    data = G2PFarmerRegistryEnricherService().enrich(forged, None)
    assert data["farmer_reference"]["first_name"] == "Abebe"  # only the signed answer counts
    assert consent(sent[0])["subject_id"] == {"type": "farmer_id", "value": FARMER}
    environment = Environment()
    environment.filters["tojson"] = lambda value: json.dumps(value)
    template = (PACKAGE / "templates/crop_farmer_search_response_intake.j2").read_text(encoding="utf-8")
    identity = json.loads(environment.from_string(template).render(expanded=data))["cs_farmer_identity"][0]
    assert identity["farmer_id"] == identity["functional_record_id"] == FARMER
    assert identity["fayda_fan_id"] == FAN and identity["date_of_birth"] == "1985-03-15"


@pytest.mark.parametrize("respond, sentence", [
    (signed([record(record_status="INACTIVE")]), "inactive in the Farmer Registry"),
    (signed([]), "No farmer with these IDs"),
    (signed([record()], kid="someone-else"), "could not be verified"),
    (lambda request: httpx.Response(503), "could not be reached"),
    (lambda request: httpx.Response(200, content=b"x" * (enricher.MAX_RESPONSE_BYTES + 1)), "could not be verified"),
], ids=["inactive", "unknown", "unsigned", "down", "too large"])
def test_a_farmer_that_cannot_be_vouched_for_fails_the_message_readably(configured, monkeypatch, respond, sentence):
    farmer_registry(monkeypatch, respond)
    with pytest.raises(ValueError) as caught:
        G2PFarmerRegistryEnricherService().enrich(dict(NOTICE), None)
    assert sentence in str(caught.value)
    assert FARMER not in str(caught.value) and "FARMER_REFERENCE" not in str(caught.value)


def _run_gate(monkeypatch, respond, *, ask=True):
    import asyncio
    from openg2p_registry_cropsown_extension.register_domain.services import crop_intake_service as intake

    async def local_farmer(session, farmer_id):
        return (None, "ACTIVE")

    class Session:
        async def execute(self, query):
            return SimpleNamespace(first=lambda: None)

    with monkeypatch.context() as mp:
        sent = farmer_registry(mp, respond)
        mp.setattr(intake, "local_farmer", local_farmer)
        return asyncio.run(intake.farmer_gate(Session(), FARMER, FAN, ask=ask)), sent


def test_farmer_gate_with_signed_search_lets_farmer_without_fan_through(configured, monkeypatch):
    responses = [
        lambda request: httpx.Response(200, json=answer(request, [])),
        lambda request: httpx.Response(200, json=answer(request, [record(fan=None)])),
    ]
    result, sent = _run_gate(monkeypatch, lambda request: responses.pop(0)(request), ask=True)
    assert result is None
    assert len(sent) == 2


def test_farmer_gate_with_signed_search_holds_approval_and_lets_submit_for_two_records(configured, monkeypatch):
    two = signed([record(farmer_id=FARMER), record(farmer_id="FR-0000000002")])
    held, sent_approve = _run_gate(monkeypatch, two, ask=True)
    submitted, sent_submit = _run_gate(monkeypatch, two, ask=False)
    assert len(sent_approve) == len(sent_submit) == 1
    assert "could not be verified" in held and "reason: the returned records" in held
    assert submitted is None
    assert FAN not in held and "FR-0000000002" not in held
