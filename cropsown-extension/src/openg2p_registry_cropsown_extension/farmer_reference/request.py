"""Ask the Farmer Registry for a Farmer this registry does not hold yet.

Turned on by REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL (the Farmer partner API's /dci/async/search). The
request is the signed, consented search the lookup already builds; the Farmer Registry acknowledges it and later
publishes the answer to this registry's topic. The answer is ingested by the platform's pipeline (seed
97v_farmer_from_registry_search.sql), which adds the Farmer for approval. Nothing here waits for the answer.
"""
import logging

import httpx
from sqlalchemy import select

from . import messages
from .configuration import configured_lookup, setting
from .profile import ACTIVE_STATUS, FarmerReferenceError, KNOWN_STATUSES

_logger = logging.getLogger("oan-farmer-request")


def enabled() -> bool:
    return bool((setting("ASYNC_SEARCH_URL") or "").strip())


async def request_farmer(farmer_id: str, fayda_fan_id: str | None = None, fayda_fin: str | None = None) -> bool:
    """Send the asynchronous search; True when the Farmer Registry acknowledged it."""
    if not enabled():
        return False
    try:
        lookup = configured_lookup()
        request = lookup.build_request(farmer_id, fayda_fan_id, fin=fayda_fin, statuses=(ACTIVE_STATUS,))
        async with httpx.AsyncClient(timeout=lookup.config.timeout_seconds, follow_redirects=False) as client:
            response = await client.post(setting("ASYNC_SEARCH_URL").strip(), json=request)
        ack = ((response.json() or {}).get("message") or {})
        if response.status_code == 200 and ack.get("ack_status") == "ACK":
            return True
        _logger.warning("Farmer search was not acknowledged: %s %s", response.status_code, ack.get("error"))
    except (FarmerReferenceError, httpx.HTTPError, ValueError, OSError) as error:
        _logger.warning("Farmer search could not be sent: %s", type(error).__name__)
    return False


def _digits(value) -> str:
    return "".join(str(value or "").split())


async def local_farmer(session, farmer_id: str):
    """(Fayda FAN, Fayda FIN, record status) of the local Farmer with this Farmer ID, or None."""
    from ..register_domain.models import G2PRegisterFarmer
    return (await session.execute(select(
        G2PRegisterFarmer.fayda_fan_id,
        G2PRegisterFarmer.fayda_fin,
        G2PRegisterFarmer.record_status,
    ).where(
        G2PRegisterFarmer.functional_record_id == farmer_id,
        G2PRegisterFarmer.record_status.in_(KNOWN_STATUSES),
    ).order_by(G2PRegisterFarmer.record_status).limit(1))).first()


async def farmer_gate(session, farmer_id: str, fan: str | None = None, fin: str | None = None,
                      *, ask: bool = True) -> str | None:
    """The sentence that stops approval, or None when the Farmer is active here and its IDs agree.

    A Farmer this registry does not hold is asked for from the Farmer Registry when that is switched on, and
    refused outright when it is not (nothing else can vouch for it). An inactive Farmer is refused without
    asking the Farmer Registry again. A Fayda ID that differs from the Farmer's own is refused, so a record
    cannot be linked to a Farmer by an ID that belongs to someone else."""
    local = await local_farmer(session, farmer_id)
    if local is None:
        if not enabled():
            return (f"The farmer {farmer_id} is not in this registry and fetching farmers from the Farmer Registry "
                    "is not switched on")
        if ask:
            await request_farmer(farmer_id, fan, fin)
        return f"The farmer {farmer_id} is being added from the Farmer Registry. Approve again in a minute"
    if len(local) > 2 and local[2] != ACTIVE_STATUS:
        return messages.explain("FARMER_REFERENCE_SOURCE_INACTIVE", {"farmer_id": farmer_id})
    for declared, stored in ((fan, local[0]), (fin, local[1])):
        if _digits(declared) and _digits(stored) and _digits(declared) != _digits(stored):
            return f"The Fayda ID entered does not belong to farmer {farmer_id}"
    return None


async def registry_identity_problem(farmer_id: str, fayda_fan_id: str | None = None,
                                    fayda_fin: str | None = None) -> str | None:
    """The sentence that stops Submit when the Farmer Registry says the Farmer is inactive or the Fayda ID is not theirs.

    For a Farmer this registry does not hold yet, the declared Fayda ID cannot be compared with a local
    record, so the Farmer Registry is asked (the signed lookup). Its definite answers that the Farmer is
    inactive or the IDs belong to different farmers stop Submit; a Farmer it does not have yet, or one it
    cannot be reached about, is left to the approval check (farmer_gate), as before. Nothing is asked when
    no Fayda ID was entered."""
    if not (_digits(fayda_fan_id) or _digits(fayda_fin)):
        return None
    try:
        await configured_lookup().lookup(farmer_id, fayda_fan_id, fin=fayda_fin)
    except FarmerReferenceError as error:
        code = str(error)
        if code == "FARMER_REFERENCE_SOURCE_INACTIVE":
            return messages.explain(code, {"farmer_id": farmer_id})
        if code == "FARMER_REFERENCE_IDENTITY_MISMATCH":
            return messages.explain(code, {"farmer_id": farmer_id, "fayda_fan_id": fayda_fan_id,
                                                 "fayda_fin": fayda_fin})
        _logger.info("Fayda ID not checked at Submit: %s", error)
    return None
