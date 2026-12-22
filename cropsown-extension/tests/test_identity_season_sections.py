"""Identity and Production Season are independently saveable intake sections."""

import asyncio
import sys
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_crop_sown import (
    G2PRegisterDomainServiceCropSown,
    validate_production_season_fields,
)

YEAR = str(date.today().year)


def validate(record):
    service = G2PRegisterDomainServiceCropSown()
    asyncio.run(service.validate_domain_attributes([record]))


@pytest.mark.parametrize(
    "identity",
    [
        {
            "farmer_id": "FR-0000000001",
            "fayda_fan_id": None,
        },
        {
            "farmer_id": "FR-0000000001",
            "fayda_fan_id": "0012345678901234",
        },
        {
            "farmer_id": "",
            "fayda_fan_id": "0012345678901234",
        },
    ],
)
def test_identity_next_does_not_require_unvisited_production_season(identity):
    validate(dict(identity))


def test_production_season_next_does_not_require_identity_in_same_payload():
    validate({"crop_year": YEAR, "production_season": "SEASON_MEHER"})


@pytest.mark.parametrize(
    "values,field",
    [
        ({"crop_year": YEAR, "production_season": None}, "Production season"),
    ],
)
def test_missing_season_values_name_the_owning_section(values, field):
    with pytest.raises(G2PRegistryException) as error:
        validate(values)
    assert field in error.value.message
    assert "Production season section" in error.value.message
    assert "Farmer Identity" not in error.value.message


def test_identity_takes_either_the_farmer_id_or_the_fan():
    # Either one is enough: a Farmer ID alone, or a FAN alone, identifies the farmer. Saving a section
    # with neither is allowed (a partial draft); the required widgets and the Submit check ask for one.
    validate({"farmer_id": "FR-0000000001", "fayda_fan_id": None})
    validate({"farmer_id": "", "fayda_fan_id": "0012345678901234"})


def test_submit_validation_keeps_season_required_even_when_not_visited():
    with pytest.raises(G2PRegistryException, match="") as error:
        validate_production_season_fields(
            {"crop_year": None, "production_season": None}
        )
    assert "Production season" in error.value.message


def test_the_crop_year_is_left_to_its_list_and_required_widget():
    # Not a year rule of this service: CROP_YEAR (Master Data) and the required widget own it.
    validate({"crop_year": "2024", "production_season": "SEASON_MEHER"})
    validate_production_season_fields({"crop_year": "", "production_season": "SEASON_MEHER"})


@pytest.mark.parametrize("season", ["SEASON_MEHER", "SEASON_BELG", "SEASON_IRRIGATION", "MEHER", "CROP_SEASON_BELG"])
def test_a_known_season_is_taken(season):
    validate({"crop_year": YEAR, "production_season": season})
    validate_production_season_fields({"crop_year": YEAR, "production_season": season})


@pytest.mark.parametrize("season", ["SEASON_MEHAR", "Summer"])
def test_an_unknown_season_is_refused_on_save_and_submit(season):
    # A typed code (file import) that is no season: refused before approval, so the
    # Crop Sown id never falls back to the seasonless form.
    for check in (validate, validate_production_season_fields):
        with pytest.raises(G2PRegistryException) as error:
            check({"crop_year": YEAR, "production_season": season})
        assert f"Production season: {season} is not a known season" in error.value.message
        assert "Production season section" in error.value.message


def test_unrelated_section_does_not_request_identity_or_season():
    validate({"da_name": "Aster"})


@pytest.mark.parametrize(
    "section",
    [
        "cropsown_cropsown_record_section_01",
        "cropsown_intake_season_section_01",
        "cropsown_common_intake_season_section_01",
    ],
)
@pytest.mark.parametrize(
    "proposed,refused",
    [
        ({"crop_year": YEAR, "production_season": "SEASON_MEHER"}, False),
        ({"production_season": "CROP_SEASON_MEHER"}, False),
        ({"farmer_name": "Aster"}, False),
        ({"crop_year": "1900"}, True),
        ({"production_season": "SEASON_BELG"}, True),
        ({"crop_year": None}, True),
    ],
)
def test_native_record_payload_keeps_established_year_and_season(
    monkeypatch, section, proposed, refused
):
    from openg2p_registry_core.services.g2p_register_change_request_service import (
        G2PRegisterChangeRequestService,
    )

    # The pure fixture has no selected ORM extension. Keep its fake session's
    # model local; actual native ORM/save coverage runs separately below.
    monkeypatch.setitem(
        sys.modules,
        "openg2p_registry_cropsown_extension.register_domain.models",
        SimpleNamespace(G2PRegisterCropSown=object),
    )

    record = SimpleNamespace(
        internal_record_id="record", crop_year=YEAR, production_season="SEASON_MEHER"
    )
    session = SimpleNamespace(get=AsyncMock(return_value=record))
    service = SimpleNamespace(
        _get_change_request_payload=AsyncMock(
            return_value=SimpleNamespace(
                change_payload=[
                    {
                        "internal_record_id": "record",
                        "edit_action": "UPDATE",
                        **proposed,
                    }
                ]
            )
        )
    )
    monkeypatch.setattr(
        G2PRegisterChangeRequestService, "get_component", lambda: service
    )
    cr = SimpleNamespace(
        internal_record_id="record", change_request_id="cr", section_id=section
    )
    check = G2PRegisterDomainServiceCropSown()._check_immutable_header_season_and_year(
        cr, session
    )
    if refused:
        with pytest.raises(G2PRegistryException) as error:
            asyncio.run(check)
        assert "Keep its original value" in error.value.message
    else:
        asyncio.run(check)
