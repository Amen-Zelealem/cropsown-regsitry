"""The place the Planning form saves from the land, as ui/staff-ui/.../landLocation.ts sends it."""
import asyncio

from openg2p_registry_cropsown_extension.register_domain.schemas import G2PRegisterSchemaCropSown
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_crop_sown import (
    G2PRegisterDomainServiceCropSown,
)

LEVELS = ("region", "zone", "woreda", "kebele")


def sent(*codes):
    hierarchy = [{"level_id": level, "level": level, "level_mnemonic": level, "level_value_id": code,
                  "level_value_mnemonic": f"Name {code}"} for level, code in zip(LEVELS, codes)]
    chain = {"hierarchy": hierarchy, "lowest_level_value_id": codes[-1]} if codes else None
    return {**{key: None for level in LEVELS for key in (level, f"{level}_name")},
            "geo_lowest_level_value_id": codes[-1] if codes else None, "geo_code_hierarchy_json": chain,
            "latitude": "9.5" if codes else None, "longitude": "38.5" if codes else None}


def stored(record):
    service = G2PRegisterDomainServiceCropSown.__new__(G2PRegisterDomainServiceCropSown)
    asyncio.run(service._sync_address_names_on_record(record))
    return record


def test_a_shorter_place_leaves_nothing_of_the_levels_below():
    record = stored(sent("R1", "Z1", "W1"))
    assert [record[level] for level in LEVELS] == ["R1", "Z1", "W1", None]
    assert [record[f"{level}_name"] for level in LEVELS] == ["Name R1", "Name Z1", "Name W1", None]


def test_no_place_empties_every_level():
    assert set(stored(sent()).values()) == {None}


def test_the_register_accepts_the_place_when_the_intake_is_approved():
    for codes in ((), ("R1",), ("R1", "Z1", "W1", "K1")):
        record = stored(sent(*codes))
        schema = G2PRegisterSchemaCropSown.model_validate(record)
        assert schema.geo_code_hierarchy_json == record["geo_code_hierarchy_json"]


def test_unmatched_kebele_name_is_kept_with_kebele_null_and_accepted_by_schema():
    partial = {**sent("R1", "Z1", "W1"), "kebele": None, "kebele_name": "Bensa 01"}
    record = stored(partial)
    assert [record[level] for level in LEVELS] == ["R1", "Z1", "W1", None]
    assert [record[f"{level}_name"] for level in LEVELS] == ["Name R1", "Name Z1", "Name W1", "Bensa 01"]
    schema = G2PRegisterSchemaCropSown.model_validate(record)
    assert schema.kebele is None
    assert schema.kebele_name == "Bensa 01"

    name_only = {**sent(), "kebele": None, "kebele_name": "Gorbi Arba"}
    record_only = stored(name_only)
    assert record_only["geo_code_hierarchy_json"] is None
    assert record_only["kebele"] is None
    assert record_only["kebele_name"] == "Gorbi Arba"
    schema_only = G2PRegisterSchemaCropSown.model_validate(record_only)
    assert schema_only.kebele is None
    assert schema_only.kebele_name == "Gorbi Arba"
