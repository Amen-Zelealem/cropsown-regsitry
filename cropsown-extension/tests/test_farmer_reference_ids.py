"""Farmer ID and FAN rules, and which declared IDs a Farmer Registry answer must carry."""
import pytest

from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services import (
    g2p_cropsown_enricher_services as profile)
from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import FarmerReferenceError

FARMER10, FARMER12 = "FR-0123456789", "FR-2345678901"
TWELVE_DIGITS, FAN = "001234567890", "0012345678901234"


def test_the_identity_is_normalised_and_blanks_are_left_out():
    assert profile.intake_identity({"farmer_id": f" {FARMER10} ", "fayda_fan_id": "0012 3456 7890 1234"}) == {
        "farmer_id": FARMER10, "fayda_fan_id": FAN}
    assert profile.intake_identity({"fayda_fan_id": FAN}) == {"fayda_fan_id": FAN}
    # a FIN is not an identifier of this registry: it is never read
    assert profile.intake_identity({"farmer_id": FARMER12, "fayda_fin": TWELVE_DIGITS}) == {"farmer_id": FARMER12}


def test_something_must_be_declared():
    for nothing in ({}, {"farmer_id": "", "fayda_fan_id": None}):
        with pytest.raises(FarmerReferenceError):
            profile.intake_identity(nothing)


@pytest.mark.parametrize("record,field", [({"fayda_fan_id": TWELVE_DIGITS}, "INVALID_UID"),
                                          ({"farmer_id": "FR-123"}, "INVALID_FARMER_ID")])
def test_a_12_digit_number_is_not_a_fan(record, field):
    with pytest.raises(FarmerReferenceError, match=field):
        profile.intake_identity(record)


def test_partial_drafts_are_normalised_in_place():
    from openg2p_registry_cropsown_extension.register_domain.services.field_rules import clean_records

    record = {"farmer_id": f" {FARMER10} ", "fayda_fan_id": ""}
    assert clean_records([record]) == []
    assert record == {"farmer_id": FARMER10, "fayda_fan_id": None}  # a blank identity is stored as nothing
    assert [issue.field for issue in clean_records([{"farmer_id": "FR-" + "\u0661" * 10}])] == ["farmer_id"]
