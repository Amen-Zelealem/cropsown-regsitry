"""What a list or an export shows of a person (Personal Data Protection Proclamation 1321/2024, articles 2, 17, 49).

The full values are only in the answer for one opened record. personal_data_fields.json holds the fields to mask.
No platform imports, so it can be tested on its own.
"""
import json
import re
from pathlib import Path

HIDDEN = "****"
PERSON_REGISTERS = frozenset({"farmer", "cropsown"})
RULES = frozenset({"show", "keep", "hide", "id", "name", "email", "year"})


def load_fields(text: str) -> dict:
    """{field: {"list": rule, "export": rule}}, only for the fields to mask; of a field named twice the last one counts.

    A name that no record has is never looked up. A rule that does not exist hides the value.
    """
    return {
        name: {where: rule if rule in RULES else "hide" for where, rule in rules.items()}
        for name, rules in json.loads(text).items()
    }


FIELDS = load_fields(Path(__file__).with_name("personal_data_fields.json").read_text(encoding="utf-8"))
# FR-9000000001, a FAN, a phone number; not REG/S1/2026/00001, a date, an area or part of a UUID.
_PERSON_ID = re.compile(r"(?<![\w/.*-])(?:FR-|\+)?\d{9,16}(?![\w/.*-])", re.IGNORECASE)
_FARMER_ID = re.compile(r"FR-\d{9,16}")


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


def _mask(where: str, name: str, value, register: str):
    rule = FIELDS.get(name, {}).get(where, "show")
    if name == "record_name" and register.lower() not in PERSON_REGISTERS:
        rule = "show"
    if rule == "keep" or value is None or value == "":
        return value
    if rule == "hide":
        return HIDDEN
    if rule == "year":
        year = re.search(r"(?<!\d)\d{4}(?!\d)", str(value))
        return year.group() if year else HIDDEN
    if isinstance(value, dict):
        return {key: _mask(where, key, item, register) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_mask(where, name, item, register) for item in value]
    if rule == "id":
        return mask_id(str(value))
    if rule == "name":
        return mask_name(str(value))
    if rule == "email":
        user, at, domain = str(value).partition("@")
        return user[:1] + HIDDEN + at + domain
    # Exact type: an enum or another str subclass keeps its type.
    return mask_ids_in(value) if type(value) is str else value


def mask_field(name: str, value, register: str = ""):
    """The value of one field as a list shows it."""
    return _mask("list", name, value, register)


def mask_export_field(name: str, value, register: str = ""):
    """The value of one field as an export shows it."""
    return _mask("export", name, value, register)


def mask_list_row(row, register: str = "", search_text: str | None = None):
    """A copy of one result of a list: a record, an intake or a change request (pydantic models).

    A complete Farmer ID that was searched for stays readable: the DA app matches a farmer's records by it.
    """
    register = getattr(row, "register_mnemonic", None) or register
    searched = search_text if _FARMER_ID.fullmatch(search_text or "") else None

    def shown(name, value):
        return value if searched and value == searched else mask_field(name, value, register)

    changes = {
        name: shown(name, getattr(row, name))
        for name in ("record_name", "functional_record_id", "foundational_id", "link_foundational_id", "change_payload")
        if getattr(row, name, None)
    }
    if getattr(row, "display_fields", None):
        changes["display_fields"] = [
            field.model_copy(update={"value": shown(field.field_name, field.value)})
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
