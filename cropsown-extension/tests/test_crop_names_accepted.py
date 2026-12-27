"""Every crop of the Master Data list can be saved in all four crop forms with the names the list gives it.

The form fills Scientific name and Local name from the chosen crop. fixtures/crop_names.json is a copy of
the names in the ETH-OAN pack of openg2p-data (its "source" says which commit); renew it when the list changes."""
import asyncio
import importlib
import json
from pathlib import Path

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

SERVICES = "openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_"
FORMS = {
    "planning": "G2PRegisterDomainServicePlanning",
    "cultivation": "G2PRegisterDomainServiceCultivation",
    "sowing": "G2PRegisterDomainServiceSowing",
    "harvest": "G2PRegisterDomainServiceHarvest",
}
NAMES = ("scientific_name", "local_name")
CROPS = json.loads((Path(__file__).parent / "fixtures/crop_names.json").read_text(encoding="utf-8"))["crops"]


def refusal(form, **fields):
    """The message the form refuses the row with, or None when the row passes."""
    service = getattr(importlib.import_module(SERVICES + form), FORMS[form])()
    row = {"land_id": "L1", "season": "SEASON_MEHER", "production_season": "SEASON_MEHER", **fields}
    try:
        asyncio.run(service.validate_domain_attributes([row], session=None))
    except G2PRegistryException as error:
        return error.message
    return None


def test_the_copy_holds_the_list():
    assert len(CROPS) > 100
    assert len({crop["code"] for crop in CROPS}) == len(CROPS)
    assert "× Triticosecale" in {crop.get("scientific_name") for crop in CROPS}


@pytest.mark.parametrize("form", FORMS)
def test_every_crop_of_the_list_is_accepted_with_its_names(form):
    refused = {}
    for crop in CROPS:
        message = refusal(form, commodity=crop["code"], **{name: crop[name] for name in NAMES if name in crop})
        if message:
            refused[crop["name"]] = message
    assert not refused, refused


@pytest.mark.parametrize("form", FORMS)
def test_equal_crop_rows_on_the_same_land_and_season_are_accepted(form):
    service = getattr(importlib.import_module(SERVICES + form), FORMS[form])()
    row = {"land_id": "L1", "season": "SEASON_MEHER", "production_season": "SEASON_MEHER",
           "commodity": "CROP_TEFF"}
    asyncio.run(service.validate_domain_attributes([dict(row), dict(row)], session=None))


@pytest.mark.parametrize("module, name", [
    ("cluster", "G2PRegisterDomainServiceCluster"),
    ("cultivation_cluster", "G2PRegisterDomainServiceCultivationCluster"),
])
def test_the_same_cluster_twice_is_still_refused(module, name):
    service = getattr(importlib.import_module(SERVICES + module), name)()
    row = {"land_id": "L1", "season": "SEASON_MEHER", "cluster_name": "FPC 1"}
    service._validate_no_duplicate_cluster([row, {**row, "land_id": "L2"}])
    with pytest.raises(G2PRegistryException, match="Duplicate cluster entries"):
        service._validate_no_duplicate_cluster([row, dict(row)])


# The list has no local names yet; the same characters must pass there as well.
@pytest.mark.parametrize("form", FORMS)
def test_a_scientific_name_of_the_list_is_accepted_as_local_name(form):
    names = sorted({crop["scientific_name"] for crop in CROPS if crop.get("scientific_name")})
    refused = {name: message for name in names if (message := refusal(form, commodity="6", local_name=name))}
    assert not refused, refused


@pytest.mark.parametrize("field,label", [("scientific_name", "Scientific name"), ("local_name", "Local name")])
@pytest.mark.parametrize("form", ["planning", "cultivation"])
@pytest.mark.parametrize("value", ["<b>Teff</b>", "Teff; Maize", "Teff = 1", "Teff @ home"])
def test_other_characters_are_still_refused(form, field, label, value):
    assert (refusal(form, commodity="6", **{field: value}) or "").startswith(f"{label} can contain only")
