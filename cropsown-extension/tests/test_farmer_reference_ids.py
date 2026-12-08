"""Farmer ID, FIN and FAN rules, and which declared IDs a Farmer Registry answer must carry."""
import pytest

from openg2p_registry_cropsown_extension.farmer_reference import profile
from openg2p_registry_cropsown_extension.farmer_reference.profile import FarmerReferenceError

FARMER10, FARMER12 = "FR-0123456789", "FR-012345678901"
FIN, FAN = "001234567890", "0012345678901234"


def test_the_identity_is_normalised_and_blanks_are_left_out():
    assert profile.intake_identity({"farmer_id": f" {FARMER10} ", "fayda_fan_id": "0012 3456 7890 1234", "fayda_fin": ""}) == {
        "farmer_id": FARMER10, "fayda_fan_id": FAN}
    assert profile.intake_identity({"farmer_id": FARMER12, "fayda_fin": FIN}) == {"farmer_id": FARMER12, "fayda_fin": FIN}


def test_something_must_be_declared_unless_it_is_a_draft():
    with pytest.raises(FarmerReferenceError):
        profile.intake_identity({})
    assert profile.intake_identity({}, required=False) == {}


@pytest.mark.parametrize("record,field", [({"fayda_fin": FAN}, "FIN"), ({"fayda_fan_id": FIN}, "INVALID_UID"),
                                          ({"farmer_id": "FR-123"}, "INVALID_FARMER_ID")])
def test_a_fin_is_not_a_fan_and_the_other_way_round(record, field):
    with pytest.raises(FarmerReferenceError, match=field):
        profile.intake_identity(record)


def test_a_declared_id_must_equal_the_registry_s():
    actual = {"farmer_id": FARMER10, "fayda_fin": FIN, "fayda_fan_id": FAN}
    assert profile.matches_declared_identity({"farmer_id": FARMER10}, actual)
    assert profile.matches_declared_identity({"farmer_id": FARMER10, "fayda_fin": FIN}, actual)
    assert profile.matches_declared_identity({"farmer_id": FARMER10, "fayda_fan_id": "0012 3456 7890 1234"}, actual)
    assert not profile.matches_declared_identity({"farmer_id": FARMER10, "fayda_fin": "009999999999"}, actual)
    assert not profile.matches_declared_identity({"farmer_id": FARMER12}, actual)


def test_nothing_declared_matches_no_farmer():
    actual = {"farmer_id": FARMER10, "fayda_fin": FIN}
    assert not profile.matches_declared_identity({}, actual)
    assert not profile.matches_declared_identity({"farmer_id": "", "fayda_fin": None}, actual)


def test_partial_drafts_are_normalised_in_place():
    record = {"farmer_id": f" {FARMER10} ", "fayda_fan_id": "", "fayda_fin": None}
    profile.validate_identity_fields(record)
    assert record == {"farmer_id": FARMER10, "fayda_fan_id": "", "fayda_fin": None}
    with pytest.raises(FarmerReferenceError):
        profile.validate_identity_fields({"farmer_id": "FR-" + "١" * 12})
