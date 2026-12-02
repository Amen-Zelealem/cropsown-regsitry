"""A Farmer ID is FR- followed by exactly 10 or exactly 12 digits (the Farmer registry's new 10-digit IDs and
the existing 12-digit ones). Nothing else passes: not 11 or 13 digits, not other prefixes or digit scripts, and
the Fayda FIN stays exactly 12 digits."""

import importlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

from openg2p_registry_cropsown_extension.farmer_reference import profile
from openg2p_registry_cropsown_extension.farmer_reference.profile import FarmerReferenceError

PACKAGE = Path(importlib.import_module("openg2p_registry_cropsown_extension").__file__).parent
REPO = PACKAGE.parents[2]

ACCEPTED = ["FR-0123456789", "FR-1234567890", "FR-012345678901", "FR-297590870792"]
REJECTED = [
    "FR-", "FR-1", "FR-123456789", "FR-12345678901", "FR-1234567890123", "FR-12345678901234",
    "fr-1234567890", "FR1234567890", "FR--1234567890", "FR-123456789O", "FR-12345 67890", "XFR-1234567890",
    "FR-1234567890X", "FR-1234567890\nX", "FR-١٢٣٤٥٦٧٨٩٠", "FR-١٢٣٤٥٦٧٨٩٠١٢", "1234567890", "", "   ",
]
PATTERN = r"FR-(?:[0-9]{10}|[0-9]{12})"


@pytest.mark.parametrize("value", ACCEPTED)
def test_normalize_keeps_the_id_exactly_as_given_apart_from_edge_whitespace(value):
    assert profile.normalize_farmer_id(value) == value
    assert profile.normalize_farmer_id(f"  {value}\t") == value


@pytest.mark.parametrize("value", REJECTED + [None, 1234567890, b"FR-1234567890"])
def test_normalize_rejects_near_misses(value):
    with pytest.raises(FarmerReferenceError) as caught:
        profile.normalize_farmer_id(value)
    assert str(caught.value) == "FARMER_REFERENCE_INVALID_FARMER_ID"


def test_the_fayda_ids_are_unchanged():
    assert profile.normalize_fin("001234567890") == "001234567890"
    for bad in ("0012345678", "FR-001234567890", "0012345678901"):
        with pytest.raises(FarmerReferenceError):
            profile.normalize_fin(bad)
    assert profile.normalize_uid("0012 3456 7890 1234") == "0012345678901234"
    with pytest.raises(FarmerReferenceError):
        profile.normalize_uid("0012345678")


FRAGMENT = r"FR-(?:[0-9]{10}|[0-9]{12})"
OLD = "FR-[0-9]{12}"


@pytest.mark.parametrize("path", [
    PACKAGE / "meta_data/register-metadata/zzzzzz_field_rules.sql",
    PACKAGE / "meta_data/zz-oan/10_farmer_lookup.sql",
    PACKAGE / "meta_data/zz-oan/40_farmer_tab_layout.sql",
    PACKAGE / "meta_data/zz-oan/41_crop_record_tab_layout.sql",
    PACKAGE / "register_domain/services/g2p_register_domain_service_crop_sown.py",
])
def test_every_shipped_farmer_id_pattern_takes_ten_or_twelve_digits(path):
    text = path.read_text(encoding="utf-8")
    assert FRAGMENT in text and OLD not in text
    for value in ACCEPTED:
        assert re.fullmatch(FRAGMENT, value)
    for value in REJECTED:
        assert not re.fullmatch(FRAGMENT, value), value


def _receiver_schemas():
    """The raw notification JSON Schema and each connector notification schema in the definitions files, parsed."""
    yaml = pytest.importorskip("yaml")
    out = [("notification.schema.json",
            json.loads((REPO / "integrations/farmer-reference/notification.schema.json").read_text(encoding="utf-8")))]
    for name in ("definitions.newdev.yaml", "definitions.staging.yaml"):
        text = (REPO / "ci/deploy" / name).read_text(encoding="utf-8")
        found = 0

        def walk(node):
            nonlocal found
            if isinstance(node, dict):
                schema = node.get("validation_schema")
                if isinstance(schema, dict) and "farmer_id" in schema.get("properties", {}):
                    out.append((f"{name}#{found}", schema))
                    found += 1
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        walk(yaml.safe_load(text))
        assert found == 2, name
    return out


SCHEMAS = _receiver_schemas() if importlib.util.find_spec("yaml") else []


def _notice(farmer_id):
    return {"event_id": "4d2c:2026-10-29T10:19:00", "event_type": "farmer_reference.changed.v1",
            "farmer_id": farmer_id, "fayda_fin": "123456789012"}


@pytest.mark.parametrize("name,schema", SCHEMAS, ids=[n for n, _ in SCHEMAS])
def test_the_parsed_notice_schemas_take_ten_or_twelve_digit_ids_and_no_trailing_newline(name, schema):
    jsonschema = pytest.importorskip("jsonschema")
    validator = jsonschema.Draft7Validator(schema, format_checker=None)
    pattern = schema["properties"]["farmer_id"]["pattern"]
    assert pattern == "^FR-(?:[0-9]{10}|[0-9]{12})(?![\\s\\S])"
    for value in ACCEPTED:
        assert validator.is_valid(_notice(value)), (name, value)
    invalid = [v for v in REJECTED if v.strip()] + [f"{v}\n" for v in ACCEPTED] + [f"{v}\r\n" for v in ACCEPTED] + [
        f" {ACCEPTED[0]}", f"{ACCEPTED[1]} ", f"{ACCEPTED[0]}\u2028"]
    for value in invalid:
        assert not validator.is_valid(_notice(value)), (name, repr(value))


def test_the_messages_name_both_lengths():
    for name in ("register_domain/services/field_rules.py", "farmer_reference/messages.py",
                 "register_domain/services/g2p_register_domain_service_crop_sown.py"):
        text = (PACKAGE / name).read_text(encoding="utf-8")
        assert "FR- followed by" in text and "FR- followed by 12 digits" not in text
        assert "FR- followed by exactly 12 digits" not in text and "10 or 12 digits" in text


def _domain():
    pytest.importorskip("openg2p_registry_core")
    return importlib.import_module(
        "openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_crop_sown")


@pytest.mark.parametrize("value", ACCEPTED)
def test_crop_sown_intake_save_takes_ten_and_twelve_digit_ids(value):
    module = _domain()
    service = object.__new__(module.G2PRegisterDomainServiceCropSown)
    record = {"farmer_id": f" {value} "}
    service._validate_farmer_id(record)
    assert record["farmer_id"] == f" {value} "  # validation never rewrites the stored value


@pytest.mark.parametrize("value", [v for v in REJECTED if v.strip()])
def test_crop_sown_intake_save_rejects_near_misses(value):
    module = _domain()
    service = object.__new__(module.G2PRegisterDomainServiceCropSown)
    with pytest.raises(Exception) as caught:
        service._validate_farmer_id({"farmer_id": value})
    assert "10 or 12 digits" in str(getattr(caught.value, "message", None) or caught.value)
