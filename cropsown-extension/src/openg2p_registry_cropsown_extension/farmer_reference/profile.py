"""Farmer ID and Fayda ID rules for the Farmer link.

The Farmer ID (FR- plus 10 digits) is the link key. The Fayda ID is optional:
a FIN is 12 digits, a FAN is 16. No function here talks to the Farmer Registry.
"""
from __future__ import annotations

from collections.abc import Mapping
import re

ACTIVE_STATUS = "ACTIVE"
INACTIVE_STATUS = "INACTIVE"
KNOWN_STATUSES = (ACTIVE_STATUS, INACTIVE_STATUS)


class FarmerReferenceError(ValueError):
    """Stable diagnostic code (or a sentence) without personal values.

    ``detail`` is an optional short technical reason for the administrator (a setting name, a status
    code or an exception class); it never holds a Farmer value, a key or a token.
    """

    def __init__(self, code, detail=None):
        super().__init__(code)
        self.detail = detail


def normalize_farmer_id(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"FR-[0-9]{10}", value.strip()):
        raise FarmerReferenceError("FARMER_REFERENCE_INVALID_FARMER_ID")
    return value.strip()


def normalize_uid(value: object) -> str:
    # Display spaces are allowed; numbers are refused so leading zeros survive.
    if not isinstance(value, str):
        raise FarmerReferenceError("FARMER_REFERENCE_INVALID_UID")
    uid = "".join(value.split())
    if not re.fullmatch(r"[0-9]{16}", uid):
        raise FarmerReferenceError("FARMER_REFERENCE_INVALID_UID")
    return uid


def normalize_fin(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{12}", value.strip()):
        raise FarmerReferenceError("FIN (Fayda ID): enter exactly 12 digits. Use the FAN field for a 16-digit FAN")
    return value.strip()


_NORMALIZERS = (("farmer_id", normalize_farmer_id), ("fayda_fan_id", normalize_uid), ("fayda_fin", normalize_fin))


def intake_identity(record: Mapping, *, required=True) -> dict:
    """The declared IDs, normalised; blanks are left out."""
    result = {}
    for field, normalizer in _NORMALIZERS:
        value = record.get(field)
        if value is not None and (not isinstance(value, str) or value.strip()):
            result[field] = normalizer(value)
    if required and not (result.get("fayda_fan_id") or result.get("fayda_fin") or result.get("farmer_id")):
        raise FarmerReferenceError("Enter the Farmer ID, the 16-digit FAN or the 12-digit FIN")
    return result


def matches_declared_identity(declared: Mapping, actual: Mapping) -> bool:
    """Every declared ID equals the Farmer Registry's; nothing declared matches nobody."""
    wanted = intake_identity(declared, required=False)
    return bool(wanted) and all(actual.get(field) == value for field, value in wanted.items())


def validate_identity_fields(record: dict) -> None:
    """Normalise the IDs present in a (partial) record; blanks stay blank."""
    for field, normalizer in _NORMALIZERS:
        if record.get(field) not in (None, ""):
            record[field] = normalizer(record[field])
