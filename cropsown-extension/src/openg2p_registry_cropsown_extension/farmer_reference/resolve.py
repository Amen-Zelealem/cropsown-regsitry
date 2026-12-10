"""Find a Farmer ID from a Fayda ID alone, for intake that arrives without one."""
from __future__ import annotations

from .profile import intake_identity


async def resolve_farmer_id(lookup, *, fayda_fan_id: str | None = None,
                            fayda_fin: str | None = None) -> dict:
    """Return {"farmer_id": ...} for the active Farmer holding this FAN or FIN."""
    declared = intake_identity({"fayda_fan_id": fayda_fan_id, "fayda_fin": fayda_fin})
    if not (declared.get("fayda_fan_id") or declared.get("fayda_fin")):
        from .profile import FarmerReferenceError
        raise FarmerReferenceError("Enter the 16-digit FAN or the 12-digit FIN")
    farmer = await lookup.lookup(None, declared.get("fayda_fan_id"), fin=declared.get("fayda_fin"))
    return {"farmer_id": farmer.identity["farmer_id"]}
