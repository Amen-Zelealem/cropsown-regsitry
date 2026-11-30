"""Find a Farmer ID from a Fayda ID alone, for intake that arrives without one.

Machine intake (the iFarm datashare consumer) can carry the farmer's FAN or
FIN but no Farmer ID, and the Farmer lookup section requires both. This runs
the same signed, consent-checked Farmer lookup as an intake, with no declared
Farmer ID, and returns only the Farmer ID of the one active Farmer that holds
that Fayda ID: no other personal details leave the registry.
"""
from __future__ import annotations

from .profile import FarmerReferenceError, intake_identity

# Refusals that mean "no such farmer" rather than "try again later".
NOT_FOUND_CODES = frozenset({
    "FARMER_REFERENCE_NOT_FOUND",
    "FARMER_REFERENCE_SOURCE_NOT_APPROVED",
    "FARMER_REFERENCE_IDENTITY_MISMATCH",
})


async def resolve_farmer_id(lookup, *, fayda_fan_id: str | None = None,
                            fayda_fin: str | None = None) -> dict:
    """{"farmer_id": ...} for the Farmer holding this FAN or FIN.

    Raises FarmerReferenceError: a format refusal for a malformed Fayda ID, a
    code in NOT_FOUND_CODES when no active Farmer holds it, or another code
    when the Farmer registry cannot be reached or answers wrongly.
    """
    declared = intake_identity({"fayda_fan_id": fayda_fan_id, "fayda_fin": fayda_fin})
    farmer = await lookup.lookup(None, declared.get("fayda_fan_id"), fin=declared.get("fayda_fin"))
    return {"farmer_id": farmer.profile["farmer_id"]}
