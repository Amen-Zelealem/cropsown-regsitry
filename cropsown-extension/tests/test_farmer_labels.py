"""A Farmer shows the same words as in the Farmer Registry: the stored code, labelled by its Master Data list."""
import json

import pytest
from seed_rows import rows

# field -> (widget, Master Data list), as the Farmer Registry's own form names them.
FARMER_LISTS = {
    "cropsown_farmer_identity_section_01": {"marital_status": ("select", "MARITAL_STATUS")},
    "cropsown_farmer_personal_section_01": {"language_spoken": ("select", "LANGUAGE"),
                                           "marital_status": ("select", "MARITAL_STATUS"),
                                           "education_level": ("select", "EDUCATION_LEVEL")},
    "cropsown_farmer_socio_economic_section_01": {
        "disability_type": ("select", "DISABILITY_DOMAIN"),
        "disability_severity": ("select", "DISABILITY_SEVERITY"),
        "income_sources": ("multi-select", "SOURCE_OF_INCOME"),
        "source_of_income": ("select", "SOURCE_OF_INCOME"),
        "farming_type": ("select", "FARMING_TYPE")},
}
CASES = [(section, field, *expected) for section, fields in FARMER_LISTS.items()
         for field, expected in fields.items()]


def widgets(node):
    if isinstance(node, dict):
        if isinstance(node.get("widget-data-path"), str):
            yield node
        node = list(node.values())
    if isinstance(node, list):
        for item in node:
            yield from widgets(item)


@pytest.mark.parametrize(("section_id", "field", "kind", "attribute_id"), CASES)
def test_a_coded_farmer_field_is_labelled_by_its_master_data_list(section_id, field, kind, attribute_id):
    (section,) = [r for r in rows("g2p_register_sections") if r["section_id"] == section_id]
    (widget,) = [w for w in widgets(json.loads(section["section_ui_schema"]))
                 if w["widget-data-path"].endswith("." + field)]
    # Only a choice widget loads its list on a read-only screen; a "display" widget shows the code.
    assert widget["widget"] == kind
    source = widget["widget-data-source"]
    assert (source["type"], source["service"], source["endpoint"]) == ("api", "attributes", "values")
    assert source["params"]["attribute_id"] == attribute_id
    assert (source["valueKey"], source["labelKey"]) == ("value_code", "value_display")
