"""Estimated Crop Damage is stored as the number its Numeric(5, 2) column holds."""

import asyncio
import importlib
import json
import re
from pathlib import Path

import pytest

pytest.importorskip("openg2p_registry_core")
module = importlib.import_module(
    "openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_infestation"
)
service = object.__new__(module.G2PRegisterDomainServiceInfestation)


@pytest.mark.parametrize(
    ("value", "stored"),
    [("50", 50.0), ("10.5", 10.5), (7, 7.0), ("", None), ("  ", None), (None, None)],
)
def test_damage_is_stored_as_a_number(value, stored):
    row = {"estimated_damage_pct": value}
    asyncio.run(service.validate_domain_attributes([row]))
    assert row["estimated_damage_pct"] == stored


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("101", "between 0 and 100"),
        ("-1", "between 0 and 100"),
        ("50%", "number only"),
        ("12 percent", "number only"),
        ("1.2.3", "number only"),
    ],
)
def test_bad_damage_names_the_field(value, message):
    with pytest.raises(Exception) as failure:
        asyncio.run(service.validate_domain_attributes([{"estimated_damage_pct": value}]))
    assert message in str(failure.value)


@pytest.mark.parametrize(
    ("value", "accepted"),
    [
        ("0", True),
        ("50", True),
        ("100", True),
        ("000", True),
        ("00100.00", True),
        ("10.5", True),
        (" 50 ", True),
        ("50%", False),
        ("50.", False),
        (".5", False),
        ("100.5", False),
        ("-1", False),
        ("abc", False),
    ],
)
def test_damage_form_pattern_matches_server(value, accepted):
    sections = Path(__file__).parents[1] / "src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql"
    sql = sections.read_text(encoding="utf-8")
    damage_section = sql[sql.index('"column-key": "estimated_damage_pct"'):]
    encoded_pattern = re.search(r'"pattern":\s*"((?:\\.|[^"\\])*)"', damage_section).group(1)
    pattern = json.loads('"' + encoded_pattern + '"')
    form_accepts = re.fullmatch(pattern, value) is not None
    rules = importlib.import_module(
        "openg2p_registry_cropsown_extension.register_domain.services.field_rules"
    )
    server_accepts = not rules.clean_records([{"estimated_damage_pct": value}])
    assert form_accepts is accepted
    assert server_accepts is accepted
