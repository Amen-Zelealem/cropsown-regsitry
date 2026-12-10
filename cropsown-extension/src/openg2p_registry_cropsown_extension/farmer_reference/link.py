"""The platform's parent link of a Crop Sown record, when this registry also holds the farmer.

A record names its farmer by farmer_id (the Farmer Registry's Farmer ID), checked at Submit.
Crop Sown is a child register of the local Farmer register (master register, #351), so when
exactly one active Farmer here has that Farmer ID the parent link (link_internal_record_id)
points at it. Otherwise the link stays empty; no Farmer is created or changed.
"""
from sqlalchemy import select


async def link_local_farmer(session, farmer_model, crop) -> bool:
    """Set crop.link_internal_record_id; True if it changed."""
    if not crop.farmer_id:
        return False
    local = (await session.execute(select(farmer_model.internal_record_id).where(
        farmer_model.functional_record_id == crop.farmer_id,
        farmer_model.record_status == "ACTIVE"))).scalars().all()
    if len(local) != 1 or crop.link_internal_record_id == local[0]:
        return False
    crop.link_internal_record_id = local[0]
    return True
