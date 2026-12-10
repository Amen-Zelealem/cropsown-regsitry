"""The one check the Crop registry makes of a farmer: is the Farmer ID in the Farmer Registry?

The Farmer ID is mandatory; a Fayda ID (FIN or FAN) is optional and, when entered,
must belong to the same farmer. Nothing is stored or created: a signed lookup is
only read. The record keeps `farmer_id` (and the Fayda ID) as its link.
"""
import asyncio
import logging

from . import messages
from .configuration import configured_lookup
from .profile import FarmerReferenceError, intake_identity

_logger = logging.getLogger("oan-farmer-reference-validate")
_IDENTITY_MISMATCH = {"FARMER_REFERENCE_IDENTITY_MISMATCH"}


def issue_code(reference_code: str) -> str:
    """The Validate issue code for a Farmer lookup refusal."""
    if reference_code in messages.UNAVAILABLE:
        return "LOOKUP_UNAVAILABLE"
    if reference_code in _IDENTITY_MISMATCH:
        return "FARMER_IDENTITY_MISMATCH"
    return "FARMER_NOT_FOUND"


async def farmer_problem(record, lookup=None):
    """(issue code, sentence) when the record's Farmer cannot be linked, else None.

    A missing or malformed ID is left to the field checks and the required-field
    check, which already say so.
    """
    declared_ids = {key: (record.get(key) if hasattr(record, "get") else getattr(record, key, None))
                    for key in ("farmer_id", "fayda_fin", "fayda_fan_id")}
    declared_ids = {key: value for key, value in declared_ids.items() if value}
    try:
        declared = intake_identity(declared_ids, required=False)
    except FarmerReferenceError:
        return None
    if not declared.get("farmer_id"):
        return None
    try:
        client = lookup or configured_lookup()
        call = client.lookup(declared["farmer_id"], declared.get("fayda_fan_id"), fin=declared.get("fayda_fin"))
        # httpx times each phase, not the whole call: bound the whole lookup.
        seconds = getattr(getattr(client, "config", None), "timeout_seconds", None) or 8.0
        await asyncio.wait_for(call, seconds)
    except FarmerReferenceError as error:
        return issue_code(str(error)), messages.explain(str(error), declared_ids, getattr(error, "detail", None))
    except Exception as error:  # noqa: BLE001 - signing, transport or timeout: Validate must answer
        _logger.warning("Farmer lookup failed: %s", type(error).__name__)
        return "LOOKUP_UNAVAILABLE", messages.explain("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", declared_ids, type(error).__name__)
    return None
