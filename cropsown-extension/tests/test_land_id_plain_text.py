"""Land ID and Land ID (cluster) are plain text, typed as on the land certificate (UPID or
Adjudication ID): no format is enforced. Only a value of spaces alone is refused, on every
channel (web, ODK, file import, change requests); an empty value is left to the required rules."""
from pathlib import Path

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_cropsown_extension.register_domain.services import field_rules  # noqa: E402
from seed_rows import sections, translations

def issues(field, value):
    return [p.key for p in field_rules.clean_records([{field: value}]) if p.field == field]


@pytest.mark.parametrize("field", ["land_id", "cluster_land_id"])
@pytest.mark.parametrize("value", [
    "RN/10/06/026/09231", "rn/10/06/026/09231", "UPID 12345", "ADJ-0098", "Plot 13", "12", "OLD",
    "ደህ/10/06/026/09231", "  ADJ-0098 "])
def test_any_text_is_accepted(field, value):
    assert issues(field, value) == []


@pytest.mark.parametrize("field", ["land_id", "cluster_land_id"])
@pytest.mark.parametrize("value", [" ", "    ", "\t", " \n "])
def test_only_spaces_is_refused(field, value):
    assert issues(field, value) == ["validation_rule_land_id_blank"]


@pytest.mark.parametrize("value", ["", None])
def test_an_empty_land_id_is_left_to_the_required_rules(value):
    assert issues("land_id", value) == []


def test_a_prefixed_key_is_checked_too():
    problems = field_rules.clean_records([{"0c0343ca.land_id": "   "}])
    assert [(p.field, p.key) for p in problems] == [("land_id", "validation_rule_land_id_blank")]


def test_the_message():
    message = field_rules.explain(field_rules.Issue("cluster_land_id", "validation_rule_land_id_blank"))
    assert message == "Land ID (cluster): enter the ID from the land certificate."


def test_no_format_is_left_anywhere():
    assert not hasattr(field_rules, "LAND_ID_FORMAT") and not hasattr(field_rules, "LAND_ID_PREFIXES")
    english = translations()
    assert english["validation_rule_land_id_blank"] == "{label}: enter the ID from the land certificate."
    assert english["validation_land_id"] == "Enter the ID from the land certificate."
    seeded = str(sections()) + str(english)
    assert "validation_land_id" in str(sections())
    assert "RN or RC" not in seeded and "validation_rule_land_id_format" not in seeded


@pytest.mark.parametrize("field", ["land_id", "cluster_land_id"])
def test_fifty_characters_are_accepted_and_fifty_one_are_refused(field):
    assert issues(field, "A" * 50) == []
    assert issues(field, "A" * 51) == ["validation_rule_land_id_long"]


def test_the_too_long_message_names_the_field_and_the_limit():
    assert field_rules.explain(field_rules.Issue("land_id", "validation_rule_land_id_long")) == \
        "Land ID: enter at most 50 characters."
    assert field_rules.explain(field_rules.Issue("cluster_land_id", "validation_rule_land_id_long")) == \
        "Land ID (cluster): enter at most 50 characters."


def test_every_channel_shares_the_check():
    """Web, ODK, file import and change requests all save through validate_record_fields."""
    import asyncio

    from openg2p_registry_core.errors import G2PRegistryException

    with pytest.raises(G2PRegistryException) as error:
        asyncio.run(field_rules.validate_record_fields([{"land_id": "B" * 51}], table=True))
    assert "Land ID (row 1): enter at most 50 characters." in error.value.message
