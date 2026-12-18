"""What the person submitting an intake is told when its Farmer cannot be used.

Codes stay in logs; the submitter sees the sentence. A message that is already a
sentence (field format errors) is shown as it is.
"""
from __future__ import annotations

from collections.abc import Mapping

_CHECK_IDS = "Check the Farmer ID and Fayda ID against the farmer's Farmer Registry record and submit again"
_REGISTER_FIRST = ("If the farmer is not registered yet, register them in the Farmer Registry first; "
                   "this intake can be submitted once that registration is approved")
_TRY_AGAIN = "Nothing was submitted. Try again in a few minutes; if it keeps failing, tell the administrator"
_FARMER_ID = "Farmer ID: enter the farmer's Farmer Registry ID (FR- followed by 10 digits)"
_DIFFERENT_FARMERS = ("The Farmer ID and Fayda ID belong to different farmers in the Farmer Registry ({ids}). "
                      + _CHECK_IDS)

MESSAGES = {
    "FARMER_REFERENCE_FARMER_ID_REQUIRED": _FARMER_ID,
    "FARMER_REFERENCE_INVALID_FARMER_ID":
        "Farmer ID: enter FR- followed by exactly 10 digits, preserving leading zeroes",
    "FARMER_REFERENCE_INVALID_UID":
        "Fayda FAN: enter exactly 16 digits, or enter the 12-digit FIN instead",
    "FARMER_REFERENCE_NOT_FOUND":
        "No farmer with {ids} is in the Farmer Registry. " + _CHECK_IDS + ". " + _REGISTER_FIRST,
    "FARMER_REFERENCE_SOURCE_NOT_APPROVED":
        "The farmer with {ids} is in the Farmer Registry but not approved yet. "
        "Submit this intake after the farmer's registration is approved",
    "FARMER_REFERENCE_SOURCE_INACTIVE":
        "The farmer with {ids} is inactive in the Farmer Registry and cannot have an active crop record",
    "FARMER_REFERENCE_IDENTITY_MISMATCH": _DIFFERENT_FARMERS,
    "FARMER_REFERENCE_LOOKUP_UNAVAILABLE":
        "The Farmer Registry could not be reached to check the farmer. " + _TRY_AGAIN,
    "FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED":
        "Farmer lookups are not configured in this registry, so the farmer cannot be checked. "
        "Ask the administrator to set the Farmer Registry connection",
    "FARMER_REFERENCE_INVALID_SOURCE_URL":
        "The Farmer Registry address is not valid. Ask the administrator to correct the Farmer Registry connection",
    "FARMER_REFERENCE_INVALID_LOOKUP_LIMITS":
        "The Farmer lookup limits are set incorrectly. Ask the administrator to correct the Farmer Registry connection",
}

# The lookup could not reach or trust the Farmer Registry: nothing is wrong with what was entered.
UNAVAILABLE = {
    "FARMER_REFERENCE_LOOKUP_UNAVAILABLE", "FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED",
    "FARMER_REFERENCE_RESPONSE_REJECTED", "FARMER_REFERENCE_RESPONSE_SIGNATURE_INVALID",
    "FARMER_REFERENCE_RESPONSE_TOO_LARGE", "FARMER_REFERENCE_SOURCE_CONTRACT_INCOMPLETE",
    "FARMER_REFERENCE_INVALID_SOURCE_TIMESTAMP", "FARMER_REFERENCE_UNSAFE_SIGNATURE_ALGORITHM",
}


def _ids(identity: Mapping | None) -> str:
    identity = identity or {}
    parts = []
    if identity.get("farmer_id"):
        parts.append(f"Farmer ID {identity['farmer_id']}")
    if identity.get("fayda_fin"):
        parts.append(f"FIN {identity['fayda_fin']}")
    elif identity.get("fayda_fan_id"):
        parts.append(f"FAN {identity['fayda_fan_id']}")
    return " and ".join(parts) or "these IDs"


def explain(code: str, identity: Mapping | None = None, detail: str | None = None) -> str:
    if not code.startswith("FARMER_REFERENCE_"):
        return code
    suffix = f" (reason: {detail})" if detail else ""
    if code in MESSAGES:
        return MESSAGES[code].format(ids=_ids(identity)) + suffix
    if code in UNAVAILABLE:
        if not detail:
            suffix = " (reason: " + code.removeprefix("FARMER_REFERENCE_").lower().replace("_", " ") + ")"
        return "The Farmer Registry's answer about the farmer could not be verified. " + _TRY_AGAIN + suffix
    return ("The farmer could not be checked. Nothing was submitted. "
            f"Tell the administrator the reference {code}")
