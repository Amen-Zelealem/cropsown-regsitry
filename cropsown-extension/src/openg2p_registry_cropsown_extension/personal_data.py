"""What a list or an export shows of a person (Personal Data Protection Proclamation 1321/2024, articles 2, 17, 49).

The full values are only in the answer for one opened record. No platform imports, so it can be tested on its own.
"""
import re

HIDDEN = "****"
PERSON_REGISTERS = frozenset({"farmer", "cropsown"})
ID_FIELDS = frozenset({
    "farmer_id", "odk_farmer_id", "pula_id", "rid", "fayda_fan_id", "fayda_fin", "foundational_id",
    "link_foundational_id", "mobile_number", "da_mobile_number", "supervisor_mobile_number",
})
NAME_FIELDS = frozenset({
    "farmer_name", "da_name", "supervisor_name", "leader", "co_leader", "coordinator", "secretary",
    "collected_by_combiner",
})
FAMILY_NAME_FIELDS = frozenset(
    name + suffix for name in ("middle_name", "last_name", "grandfather_name") for suffix in ("", "_amh", "_other"))
# Hidden or shortened in exports only.
HEALTH_FIELDS = frozenset({"disabled", "disability_type", "disability_severity"})
EXACT_PLACE_FIELDS = frozenset({
    "latitude", "longitude", "altitude", "plus_code", "gps_coordinate", "crop_latitude", "crop_longitude",
    "cluster_latitude", "cluster_longitude", "shape_coordinates_json",
})
BIRTH_DATE_FIELDS = frozenset({"date_of_birth", "birth_date_ec"})
# FR-9000000001, a FAN, a phone number; not REG/S1/2026/00001, a date, an area or part of a UUID.
_PERSON_ID = re.compile(r"(?<![\w/.*-])(?:FR-|\+)?\d{9,16}(?![\w/.*-])", re.IGNORECASE)


def mask_id(value: str) -> str:
    """FR-9000000001 -> FR-90000*****: the last half of the digits is hidden."""
    if "*" in value:
        return value
    left = (sum(char.isdigit() for char in value) + 1) // 2
    shown = []
    for char in reversed(value):
        if char.isdigit() and left:
            char, left = "*", left - 1
        shown.append(char)
    return "".join(reversed(shown))


def mask_ids_in(value: str) -> str:
    return _PERSON_ID.sub(lambda match: mask_id(match.group()), value)


def mask_name(value: str) -> str:
    """Abebe Kebede FR-9000000001 -> Abebe **** FR-90000*****: the first name stays."""
    if "*" in value:
        return value
    words = value.split()
    ids = [mask_id(word) for word in words if _PERSON_ID.fullmatch(word)]
    names = [word for word in words if not _PERSON_ID.fullmatch(word)]
    return " ".join(names[:1] + ([HIDDEN] if len(names) > 1 else []) + ids)


def mask_field(name: str, value, register: str = ""):
    """The value of one field as a list or an export shows it."""
    if value is None or value == "":
        return value
    if isinstance(value, dict):
        return {key: mask_field(key, item, register) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [mask_field(name, item, register) for item in value]
    if name == "search_text" or name in FAMILY_NAME_FIELDS:
        return HIDDEN
    if name in ID_FIELDS:
        return mask_id(str(value))
    if name in NAME_FIELDS or (name == "record_name" and register.lower() in PERSON_REGISTERS):
        return mask_name(str(value))
    if name == "email":
        user, at, domain = str(value).partition("@")
        return user[:1] + HIDDEN + at + domain
    # Exact type: an enum or another str subclass keeps its type.
    return mask_ids_in(value) if type(value) is str else value


def mask_export_field(name: str, value, register: str = ""):
    """As mask_field, and without health data and the exact place; of a birth date the year."""
    if value is None or value == "":
        return value
    if name in HEALTH_FIELDS or name in EXACT_PLACE_FIELDS:
        return HIDDEN
    if name in BIRTH_DATE_FIELDS:
        year = re.search(r"(?<!\d)\d{4}(?!\d)", str(value))
        return year.group() if year else HIDDEN
    if isinstance(value, dict):
        return {key: mask_export_field(key, item, register) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [mask_export_field(name, item, register) for item in value]
    return mask_field(name, value, register)


def mask_list_row(row, register: str = ""):
    """A copy of one result of a list: a record, an intake or a change request (pydantic models)."""
    register = getattr(row, "register_mnemonic", None) or register
    changes = {
        name: mask_field(name, getattr(row, name), register)
        for name in ("record_name", "functional_record_id", "foundational_id", "link_foundational_id", "change_payload")
        if getattr(row, name, None)
    }
    if getattr(row, "display_fields", None):
        changes["display_fields"] = [
            field.model_copy(update={"value": mask_field(field.field_name, field.value, register)})
            for field in row.display_fields
        ]
    return row.model_copy(update=changes)


def mask_task(task: dict) -> dict:
    """An approval task as the task list shows it."""
    context = task.get("context") or {}
    masked = {**task, "context": mask_field("context", context, str(context.get("register_mnemonic") or ""))}
    if "search_text" in masked:
        masked["search_text"] = mask_field("search_text", masked["search_text"])
    return masked


class MaskedExportRow:
    """A record whose columns the export writer reads masked."""

    def __init__(self, record, register: str):
        self._record = record
        self._register = register

    def __getattr__(self, name):
        return mask_export_field(name, getattr(self._record, name), self._register)
