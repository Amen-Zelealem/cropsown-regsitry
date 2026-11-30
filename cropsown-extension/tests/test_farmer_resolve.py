"""Farmer ID from a Fayda ID alone (farmer_reference/resolve.py).

The source record has the shape of the Farmer registry's DCI search response
(the farmer_reference block of farmer_dci_search_response.j2) read through the
record contract deployed in helm/openg2p-cropsown-registry/values.yaml.
Synthetic keys live in memory only.
"""

import asyncio
import importlib
from datetime import UTC, datetime, timedelta

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)

lookup = importlib.import_module("openg2p_registry_cropsown_extension.farmer_reference.lookup")
profile = importlib.import_module("openg2p_registry_cropsown_extension.farmer_reference.profile")
resolve = importlib.import_module("openg2p_registry_cropsown_extension.farmer_reference.resolve")

FAN = "1234568948465649"
FIN = "001234567890"
FARMER = "FR-000000000001"
NOW = datetime.now(UTC)

# The deployed contract (values.yaml farmerReference.recordContract), identity paths only.
CONTRACT = lookup.RecordContract(
    source_id="farmer_reference.farmer_id",
    farmer_id="farmer_reference.farmer_id",
    uid="farmer_reference.fan",
    fin="farmer_reference.fin",
    approved_at="farmer_reference.approved_at",
    status="farmer_reference.record_status",
    source_query_field="functional_record_id",
    uid_query_field="foundational_id",
    fin_query_field="foundational_id",
)


class StubbedSource(lookup.FarmerLookup):
    """Answers each request with a signed Farmer-registry response, no network."""

    def __init__(self, cfg, contract, records):
        super().__init__(cfg, contract)
        self.records, self.requests = records, []

    async def _send(self, request, farmer_id, uid, *, fin=None, source_record_id=None):
        self.requests.append(request)
        body = _signed(self, request, self.records)
        return self.verify_response(body, request, farmer_id, uid, fin=fin, now=NOW,
                                    expected_source_record_id=source_record_id)


@pytest.fixture(scope="module")
def keys():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
    public = key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode()
    return private, public


def _source(keys, records):
    private, public = keys
    cfg = lookup.LookupConfig(
        url="https://synthetic-farmer.invalid/search", sender_id="synthetic-crop",
        source_id="synthetic-farmer", signing_key=private, signing_kid="synthetic-crop-key",
        source_public_key=public, source_kid="synthetic-farmer-key",
        consent_audience="synthetic-consent", consent_controller="synthetic-controller",
        consent_purpose="farmer-reference", consent_scopes=("farmer_reference",))
    return StubbedSource(cfg, CONTRACT, records)


def _farmer(fan=FAN, fin=None, status="ACTIVE"):
    return {"farmer_reference": {
        "source_record_id": "synthetic-person", "farmer_id": FARMER, "fan": fan, "fin": fin,
        "approved_at": (NOW - timedelta(seconds=10)).isoformat(), "record_status": status}}


def _signed(client, request, records):
    body = {
        "header": {
            "version": "1.0.0", "message_ts": NOW.isoformat(), "status": "succ",
            "sender_id": client.config.source_id, "receiver_id": client.config.sender_id,
            "action": "search", "message_id": request["header"]["message_id"],
            "meta": {"signature_validation": "enabled", "consent_enforcement": "enabled"},
        },
        "message": {
            "transaction_id": request["message"]["transaction_id"],
            "search_response": [{
                "status": "succ",
                "reference_id": request["message"]["search_request"][0]["reference_id"],
                "data": {"reg_records": records},
            }],
        },
    }
    body["signature"] = lookup.detached_sign(lookup.canonical(body), client.config.signing_key,
                                             client.config.source_algorithm, client.config.source_kid)
    return body


def _query(request):
    return request["message"]["search_request"][0]["search_criteria"]["query"]["value"]["expression"]["query"]


def test_fan_alone_resolves_the_farmer_id(keys):
    source = _source(keys, [_farmer()])
    result = asyncio.run(resolve.resolve_farmer_id(source, fayda_fan_id=FAN))
    assert result == {"farmer_id": FARMER}
    # Searched by the Fayda ID only, never by an invented Farmer ID.
    assert _query(source.requests[0]) == {
        "foundational_id": {"$eq": FAN}, "record_status": {"$eq": "ACTIVE"}}


def test_fin_alone_resolves_the_farmer_id(keys):
    source = _source(keys, [_farmer(fan=None, fin=FIN)])
    assert asyncio.run(resolve.resolve_farmer_id(source, fayda_fin=FIN)) == {"farmer_id": FARMER}
    assert _query(source.requests[0])["foundational_id"] == {"$eq": FIN}


def test_spaced_fan_is_searched_as_digits(keys):
    source = _source(keys, [_farmer()])
    asyncio.run(resolve.resolve_farmer_id(source, fayda_fan_id="1234 5689 4846 5649"))
    assert _query(source.requests[0])["foundational_id"] == {"$eq": FAN}


@pytest.mark.parametrize("records, code", [
    ([], "FARMER_REFERENCE_NOT_FOUND"),
    ([_farmer(status="ARCHIVED")], "FARMER_REFERENCE_SOURCE_NOT_APPROVED"),
    # A signed answer for another person's FAN never yields a Farmer ID.
    ([_farmer(fan="9999999999999999")], "FARMER_REFERENCE_IDENTITY_MISMATCH"),
])
def test_no_active_farmer_is_a_not_found_code(keys, records, code):
    with pytest.raises(profile.FarmerReferenceError) as raised:
        asyncio.run(resolve.resolve_farmer_id(_source(keys, records), fayda_fan_id=FAN))
    assert str(raised.value) == code
    assert code in resolve.NOT_FOUND_CODES


@pytest.mark.parametrize("ids", [{}, {"fayda_fan_id": "12345"}, {"fayda_fin": "12345"}])
def test_missing_or_malformed_fayda_id_is_refused_before_any_lookup(keys, ids):
    source = _source(keys, [_farmer()])
    with pytest.raises(profile.FarmerReferenceError):
        asyncio.run(resolve.resolve_farmer_id(source, **ids))
    assert source.requests == []
