"""Payload enrichers, and the signed, consented Farmer search of the Farmer Registry they rest on.

The search is POST /dci/registry/sync/search with a consent object signed by this registry. The answer must be
signed by the pinned Farmer Registry key and echo the request. Settings are REGISTRY_FARMER_REFERENCE_<name>;
the private key is read from a mounted file only.
"""
import json
import logging
import os
import re
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from uuid import uuid4

import httpx
import jwt
from jwt.utils import base64url_encode
from openg2p_registry_core.interfaces import G2PPayloadEnricherInterface
from sqlalchemy.orm import Session

_logger = logging.getLogger('g2p-payload-enricher-service')

SETTING_PREFIX = "REGISTRY_FARMER_REFERENCE_"
ACTIVE_STATUS = "ACTIVE"
INACTIVE_STATUS = "INACTIVE"
KNOWN_STATUSES = (ACTIVE_STATUS, INACTIVE_STATUS)
MAX_RESPONSE_BYTES = 1024 * 1024
TIMEOUT_SECONDS, MAX_AGE_SECONDS, CLOCK_SKEW_SECONDS = 8.0, 300, 30

_CHECK_IDS = "Check the Farmer ID and FAN against the farmer's Farmer Registry record and submit again"
_TRY_AGAIN = "Nothing was submitted. Try again in a few minutes; if it keeps failing, tell the administrator"
MESSAGES = {
    "FARMER_REFERENCE_INVALID_FARMER_ID":
        "Farmer ID: enter FR- followed by exactly 10 digits, preserving leading zeroes",
    "FARMER_REFERENCE_INVALID_UID": "Fayda Alias Number (FAN): enter exactly 16 digits",
    "FARMER_REFERENCE_NOT_FOUND":
        "No farmer with {ids} is in the Farmer Registry. " + _CHECK_IDS + ". If the farmer is not registered yet, "
        "register them in the Farmer Registry first; this intake can be submitted once that registration is approved",
    "FARMER_REFERENCE_SOURCE_NOT_APPROVED":
        "The farmer with {ids} is in the Farmer Registry but not approved yet. "
        "Submit this intake after the farmer's registration is approved",
    "FARMER_REFERENCE_SOURCE_INACTIVE":
        "The farmer with {ids} is inactive in the Farmer Registry and cannot have an active crop record",
    "FARMER_REFERENCE_IDENTITY_MISMATCH":
        "The Farmer ID and FAN belong to different farmers in the Farmer Registry ({ids}). " + _CHECK_IDS,
    "FARMER_REFERENCE_LOOKUP_UNAVAILABLE": "The Farmer Registry could not be reached to check the farmer. " + _TRY_AGAIN,
    "FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED":
        "Farmer lookups are not configured in this registry, so the farmer cannot be checked. "
        "Ask the administrator to set the Farmer Registry connection",
}
# The search could not reach or trust the Farmer Registry: nothing is wrong with what was entered.
UNAVAILABLE = {
    "FARMER_REFERENCE_LOOKUP_UNAVAILABLE", "FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED",
    "FARMER_REFERENCE_RESPONSE_REJECTED", "FARMER_REFERENCE_RESPONSE_SIGNATURE_INVALID",
    "FARMER_REFERENCE_RESPONSE_TOO_LARGE", "FARMER_REFERENCE_UNSAFE_SIGNATURE_ALGORITHM",
}


class FarmerReferenceError(ValueError):
    """A stable code (or a sentence) without personal values. ``detail`` is a short technical reason for the
    administrator (a setting name, a status or an exception class); never a Farmer value, a key or a token."""

    def __init__(self, code, detail=None):
        super().__init__(code)
        self.detail = detail


def explain(code: str, identity: Mapping | None = None, detail: str | None = None) -> str:
    """The sentence the person is told. A message that is already a sentence is shown as it is."""
    if not code.startswith("FARMER_REFERENCE_"):
        return code
    identity = identity or {}
    ids = " and ".join(f"{label} {identity[key]}" for key, label in (("farmer_id", "Farmer ID"), ("fayda_fan_id", "FAN"))
                       if identity.get(key)) or "these IDs"
    suffix = f" (reason: {detail})" if detail else ""
    if code in MESSAGES:
        return MESSAGES[code].format(ids=ids) + suffix
    suffix = suffix or " (reason: " + code.removeprefix("FARMER_REFERENCE_").lower().replace("_", " ") + ")"
    return "The Farmer Registry's answer about the farmer could not be verified. " + _TRY_AGAIN + suffix


def setting(name, default=None):
    return os.environ.get(SETTING_PREFIX + name, default)


def normalize_farmer_id(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"FR-[0-9]{10}", value.strip()):
        raise FarmerReferenceError("FARMER_REFERENCE_INVALID_FARMER_ID")
    return value.strip()


def normalize_uid(value: object) -> str:
    # Display spaces are allowed; numbers are refused so leading zeros survive.
    uid = "".join(value.split()) if isinstance(value, str) else ""
    if not re.fullmatch(r"[0-9]{16}", uid):
        raise FarmerReferenceError("FARMER_REFERENCE_INVALID_UID")
    return uid


def intake_identity(record: Mapping) -> dict:
    """The declared Farmer ID and FAN, normalised; blanks are left out, and at least one must be there."""
    result = {}
    for field, normalizer in (("farmer_id", normalize_farmer_id), ("fayda_fan_id", normalize_uid)):
        value = record.get(field)
        if value is not None and (not isinstance(value, str) or value.strip()):
            result[field] = normalizer(value)
    if not result:
        raise FarmerReferenceError("Enter either the Farmer ID (FR- followed by 10 digits) or the 16-digit FAN")
    return result


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def detached_sign(value: bytes, key: str, algorithm: str, kid: str) -> str:
    protected, _, signature = jwt.api_jws.PyJWS().encode(value, key, algorithm=algorithm, headers={"kid": kid}).split(".")
    return f"{protected}..{signature}"


def _timestamp(value) -> datetime:
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError
    return result.astimezone(timezone.utc)


def search_config() -> SimpleNamespace:
    def required(name):
        value = (setting(name) or "").strip()
        if not value:
            raise FarmerReferenceError("FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED",
                                       SETTING_PREFIX + name + " is not set")
        return value

    try:
        config = SimpleNamespace(**{name.lower(): required(name) for name in (
            "DCI_URL", "SENDER_ID", "SOURCE_ID", "SIGNING_KID", "SOURCE_KID",
            "CONSENT_AUDIENCE", "CONSENT_CONTROLLER", "CONSENT_PURPOSE")})
        config.consent_scopes = [value.strip() for value in required("CONSENT_SCOPES").split(",") if value.strip()]
        config.signing_key = Path(required("SIGNING_KEY_FILE")).read_text()
        # The Farmer Registry's public key: inline PEM, or a mounted file.
        config.source_public_key = (setting("SOURCE_PUBLIC_KEY") or "").strip() \
            or Path(required("SOURCE_PUBLIC_KEY_FILE")).read_text()
    except OSError as error:
        raise FarmerReferenceError("FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED",
                                   "the lookup settings and key files: " + type(error).__name__) from None
    config.algorithm = setting("SIGNING_ALGORITHM", "RS256")
    config.source_algorithm = setting("SOURCE_ALGORITHM", "RS256")
    if not {config.algorithm, config.source_algorithm} <= {"RS256", "EdDSA"}:
        raise FarmerReferenceError("FARMER_REFERENCE_UNSAFE_SIGNATURE_ALGORITHM")
    return config


class G2PPassThroughEnricherService(G2PPayloadEnricherInterface):
    """Returns the payload unchanged; the data model's template does the mapping.

    OpenG2P requires every semantic pattern to name an enricher class."""

    def enrich(self, data: Dict, session: Session) -> Dict:
        _logger.info("Processing G2PPassThroughEnricherService")
        return data


class G2PFarmerRegistryEnricherService(G2PPayloadEnricherInterface):
    """A message that names a farmer only by Farmer ID gets the farmer's details from the Farmer Registry.

    The details always come from the signed answer: whatever the message itself carried is replaced. A farmer
    the Farmer Registry does not have, or has as inactive, fails the message, so no Farmer is added."""

    def enrich(self, data: Dict, session: Session) -> Dict:
        try:
            reference = self.search(data.get("farmer_id"))
        except FarmerReferenceError as error:
            raise ValueError(explain(str(error), detail=error.detail)) from None
        return {**data, "farmer_reference": reference}

    def search(self, farmer_id: str | None, fan: str | None = None) -> dict:
        """The "farmer_reference" block of the one active farmer with this Farmer ID (or, with none, this FAN)."""
        declared = intake_identity({"farmer_id": farmer_id, "fayda_fan_id": fan})
        config = search_config()
        request = self.build_request(config, declared)
        try:
            # Redirects may leak signed identity and consent to another endpoint.
            with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False) as client:
                with client.stream("POST", config.dci_url, json=request) as response:
                    response.raise_for_status()
                    raw = bytearray()
                    for chunk in response.iter_bytes():
                        raw.extend(chunk)
                        if len(raw) > MAX_RESPONSE_BYTES:
                            raise FarmerReferenceError("FARMER_REFERENCE_RESPONSE_TOO_LARGE")
            body = json.loads(raw)
        except FarmerReferenceError:
            raise
        except (httpx.HTTPError, ValueError) as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            raise FarmerReferenceError("FARMER_REFERENCE_LOOKUP_UNAVAILABLE",
                                       type(error).__name__ + (f" {status}" if status else "")) from None
        return self.verify_response(config, body, request, declared)

    def build_request(self, config, declared: Mapping) -> dict:
        now = datetime.now(timezone.utc)
        timestamp = now.isoformat()
        # An expression search on the Farmer ID, which the Farmer Registry answers with the whole record (its
        # ID-type search returns another shape); a FAN entered with it is only checked against the answer.
        subject_type, query_field = (("farmer_id", "functional_record_id") if declared.get("farmer_id")
                                     else ("fayda_fan_id", "foundational_id"))
        subject = declared[subject_type]
        query = {"type": "expression", "value": {"expression": {"query": {
            query_field: {"$eq": subject}, "record_status": {"$in": list(KNOWN_STATUSES)}}}}}
        consent = {
            "@context": "https://openg2p.org/contexts/consent_object.jsonld",
            "@type": "ConsentObject", "jti": uuid4().hex, "aud": config.consent_audience,
            "data_controller": config.consent_controller, "data_scopes": config.consent_scopes,
            "fetch_type": "oneshot", "issued_at": timestamp,
            "purpose": {"code": config.consent_purpose, "text": "Farmer reference check"},
            "subject_id": {"type": subject_type, "value": subject},
            "validity": {"valid_from": timestamp, "valid_until": (now + timedelta(minutes=5)).isoformat()},
        }
        consent_jws = jwt.api_jws.PyJWS().encode(canonical(consent), config.signing_key,
            algorithm=config.algorithm, headers={"kid": config.signing_kid})
        header = {"version": "1.0.0", "message_id": uuid4().hex, "message_ts": timestamp,
                  "action": "search", "sender_id": config.sender_id, "receiver_id": config.source_id,
                  "total_count": 1, "is_msg_encrypted": False}
        message = {"transaction_id": uuid4().hex, "search_request": [{"reference_id": uuid4().hex,
            "timestamp": timestamp, "locale": "eng", "search_criteria": {
                "version": "1.0.0", "reg_type": "Farmer", "reg_record_type": "Farmer",
                "query_type": "expression", "query": query, "authorize": {"consent_jws": consent_jws}}}]}
        signature = detached_sign(canonical({"header": header, "message": message}),
                                  config.signing_key, config.algorithm, config.signing_kid)
        return {"signature": signature, "header": header, "message": message}

    def verify_response(self, config, body: object, request: dict, declared: Mapping) -> dict:
        now = datetime.now(timezone.utc)
        try:
            signature = body["signature"]
            left, empty, right = signature.split(".")
            protected = jwt.get_unverified_header(signature)
            if (empty or protected.get("kid") != config.source_kid or protected.get("alg") != config.source_algorithm
                    or set(protected.get("crit", [])) - {"b64"}):
                raise ValueError
            # Ignore untrusted jku/x5u/key claims; only this server-pinned key is used.
            signed = canonical({"header": body["header"], "message": body["message"]})
            if protected.get("b64", True) is False:
                jwt.api_jws.PyJWS().decode_complete(signature, config.source_public_key,
                    algorithms=[config.source_algorithm], detached_payload=signed)
            else:
                jwt.api_jws.PyJWS().decode_complete(f"{left}.{base64url_encode(signed).decode('ascii')}.{right}",
                    config.source_public_key, algorithms=[config.source_algorithm])
        except (jwt.PyJWTError, ValueError, TypeError, KeyError, AttributeError) as error:
            raise FarmerReferenceError("FARMER_REFERENCE_RESPONSE_SIGNATURE_INVALID", type(error).__name__) from None
        check = "the answer's header"
        try:
            header, message = body["header"], body["message"]
            failed = [name for name, bad in (
                ("version", header.get("version") != "1.0.0"),
                ("is_msg_encrypted", header.get("is_msg_encrypted", False) is not False),
                ("status", header.get("status") != "succ"),
                ("sender_id", header.get("sender_id") != config.source_id),
                ("receiver_id", header.get("receiver_id") != config.sender_id),
                ("action", header.get("action") != "search"),
                ("message_id", header.get("message_id") != request["header"]["message_id"]),
                ("transaction_id", message.get("transaction_id") != request["message"]["transaction_id"]),
                ("signature_validation", (header.get("meta") or {}).get("signature_validation") != "enabled"),
                ("consent_enforcement", (header.get("meta") or {}).get("consent_enforcement") != "enabled")) if bad]
            if failed:
                # Protocol constants only: which header fields differ, and the Farmer Registry's own status words.
                reason = " ".join(f"{key}={str(header.get(key))[:60]}" for key in
                                  ("status", "status_reason_code", "status_reason_message") if header.get(key))
                check = "the answer's header: " + ",".join(failed) + (" (" + reason + ")" if reason else "")
                raise ValueError
            check = "the answer's time"
            if not -CLOCK_SKEW_SECONDS <= (now - _timestamp(header["message_ts"])).total_seconds() <= MAX_AGE_SECONDS:
                raise ValueError
            check = "the search response"
            (item,) = message["search_response"]
            check = "the search result status"
            if (item["status"] != "succ" or item["reference_id"] !=
                    request["message"]["search_request"][0]["reference_id"]):
                raise ValueError
            check = "the returned records"
            records = item["data"]["reg_records"]
            if records == []:
                raise FarmerReferenceError("FARMER_REFERENCE_NOT_FOUND")
            (record,) = records
            reference = record["farmer_reference"]
            farmer_id = normalize_farmer_id(reference["farmer_id"])
            if declared.get("farmer_id") not in (None, farmer_id):
                raise FarmerReferenceError("FARMER_REFERENCE_IDENTITY_MISMATCH")
            status = reference["record_status"]
            if status == INACTIVE_STATUS:
                raise FarmerReferenceError("FARMER_REFERENCE_SOURCE_INACTIVE")
            if declared.get("fayda_fan_id") and normalize_uid(reference["fan"]) != declared["fayda_fan_id"]:
                raise FarmerReferenceError("FARMER_REFERENCE_IDENTITY_MISMATCH")
            check = "the farmer's approval"
            source_id = reference["source_record_id"]
            if (not isinstance(source_id, str) or not source_id.strip() or len(source_id) > 200
                    or status != ACTIVE_STATUS
                    or _timestamp(reference["approved_at"]) > now + timedelta(seconds=CLOCK_SKEW_SECONDS)):
                raise FarmerReferenceError("FARMER_REFERENCE_SOURCE_NOT_APPROVED")
        except FarmerReferenceError:
            raise
        except (AttributeError, TypeError, KeyError, ValueError) as error:
            missing = f" (no {error.args[0]})" if isinstance(error, KeyError) and error.args else ""
            raise FarmerReferenceError("FARMER_REFERENCE_RESPONSE_REJECTED", check + missing) from None
        return {**reference, "farmer_id": farmer_id}
