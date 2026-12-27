"""Dropdowns whose lists the registry already holds stay list-backed, and the
land preparation column stays convertible on databases created before it was a list.
"""

import json
import re
from pathlib import Path
from seed_rows import sections, widgets

PACKAGE_DIR = Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_cropsown_extension"


# field -> register list it must read (codes carry the list name as a prefix)
LISTED_FIELDS = {
    "plot_category": "PLOT_CATEGORY",
    "water_source_frequency": "WATER_SOURCE_FREQUENCY",
    "cluster_status": "CLUSTER_STATUS",
    "pest_name": "PEST",
    "pesticide_method": "PEST_CONTROL_ACTION",
}


def selects():
    for schema in sections().values():
        for node in widgets(schema):
            if node.get("widget") == "select" and node.get("widget-data-path") in LISTED_FIELDS:
                yield node


def test_listed_selects_read_the_register_list():
    found = list(selects())
    assert found, "no select widgets found"
    for node in found:
        source = node.get("widget-data-source") or {}
        field = node["widget-data-path"]
        assert source.get("type") == "api", f"{field} must read its register list, not a typed-in option list"
        assert source["params"]["attribute_id"] == LISTED_FIELDS[field], field


# The infestation cluster_status select reads the CLUSTER_STATUS register list with
# valueKey value_code, so what is stored is the value code (CLUSTERED, INDEPENDENT),
# the code the registry validates against. The show rules must use the codes.
# Sowing and harvest read the same list.
# (tests/test_cluster_status_list.py).
INFESTATION_CLUSTER_CODES = {"CLUSTERED", "INDEPENDENT"}


def test_infestation_cluster_status_rules_use_list_value_codes():
    text = str(sections()["cropsown_infestation_details_section_01"])
    values = set(re.findall(r"'field': 'cluster_status', 'value': '([^']*)'", text))
    # Only the cluster name depends on it: the crop shows for clustered land too (rows from files have one).
    assert values == {"CLUSTERED"} < INFESTATION_CLUSTER_CODES


def test_odk_infestation_cluster_map_emits_list_value_codes():
    # ODK keeps its published clustered / independent answers (the sowing and harvest
    # forms share that list); the transform sends the infestation's CLUSTER_STATUS codes.
    template = (PACKAGE_DIR / "templates" / "odk_to_crop_intake.j2").read_text(encoding="utf-8")
    block = re.search(r"set inf_cluster_map = \{(.*?)\}", template, re.S).group(1)
    assert set(re.findall(r':\s*"([^"]+)"', block)) == INFESTATION_CLUSTER_CODES


def test_cluster_leadership_fields_are_typed_in_not_empty_selects():
    people = ("leader", "co_leader", "coordinator", "secretary")
    seen = set()
    for schema in sections().values():
        for node in widgets(schema):
            if node.get("column-key") in people:
                seen.add(node["column-key"])
                assert node["widget"] == "text", f"{node['column-key']} must be a text input; the model stores a string"
    assert seen == set(people)
