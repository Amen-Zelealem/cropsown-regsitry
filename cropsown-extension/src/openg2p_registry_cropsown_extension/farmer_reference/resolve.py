"""Find a Farmer ID from a Fayda ID alone, for intake that arrives without one."""
from __future__ import annotations

from .profile import FarmerReferenceError, intake_identity

NOT_FOUND_CODES = frozenset({
    "FARMER_REFERENCE_NOT_FOUND",
    "FARMER_REFERENCE_SOURCE_NOT_APPROVED",
    "FARMER_REFERENCE_IDENTITY_MISMATCH",
})


async def resolve_farmer_id(lookup, *, fayda_fan_id: str | None = None,
                            fayda_fin: str | None = None) -> dict:
    """Return {"farmer_id": ...} for the active Farmer holding this FAN or FIN."""
    declared = intake_identity({"fayda_fan_id": fayda_fan_id, "fayda_fin": fayda_fin})
    farmer = await lookup.lookup(None, declared.get("fayda_fan_id"), fin=declared.get("fayda_fin"))
    return {"farmer_id": farmer.profile["farmer_id"]}
