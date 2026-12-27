"""Pest name is typed text on the web form and ODK."""
from pathlib import Path

import pytest
from seed_rows import sections, widgets

SRC = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension"


def test_a_text_pest_name_is_not_checked_against_master_data():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_core.services.g2p_attribute_value_validator import G2PAttributeValueValidator
    text = {"widget": "text", "column-key": "pest_name", "widget-data-path": "pest_name"}
    listed = {"widget": "select", "column-key": "pest_type",
              "widget-data-source": {"type": "api", "params": {"attribute_id": "PEST"}}}
    assert G2PAttributeValueValidator.field_map_from_ui_schema([text, listed]) == {"pest_type": "PEST"}


def test_the_web_form_asks_pest_name_as_text_without_a_list():
    found = [w for w in widgets(sections()["cropsown_infestation_details_section_01"])
             if w.get("column-key") == "pest_name"]
    assert found
    for node in found:
        assert node["widget"] == "text" and "widget-data-source" not in node
