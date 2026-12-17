"""The Crop Sown record's first tab reads as a crop record, a farmer and Fayda IDs.

"""

import json
import re
from seed_rows import sections, widgets as all_widgets

REGISTER = "6b06a95a-9a6c-5a33-a33d-c1625716c59c"


TAB_SECTIONS = ("cropsown_cropsown_record_section_01", "cropsown_cropsown_location_section_03")


def widgets(node):
    return (found for found in all_widgets(node) if "widget-id" in found)


def test_record_section_columns_and_labels():
    record = sections()["cropsown_cropsown_record_section_01"]
    assert record["section-title"] == "Crop record"
    columns = [[w["widget-id"] for w in panel["widgets"]] for panel in record["panels"][0]["panels"]]
    assert columns == [["functional_record_id", "crop_year", "production_season"],
                       ["farmer_id", "farmer_name"],
                       ["fayda_fan_id", "fayda_fin"]]
    labels = {w["widget-id"]: w["widget-label"] for w in widgets(record)}
    assert labels["fayda_fan_id"] == "Fayda FAN ID"
    assert labels["fayda_fin"] == "Fayda FIN"
    assert labels["farmer_name"] == "Farmer name"


def test_location_section_labels():
    location = sections()["cropsown_cropsown_location_section_03"]
    assert location["section-title"] == "Crop location"
    labels = {w["widget-id"]: w["widget-label"] for w in widgets(location)}
    assert labels == {"cropsown_geo_hierarchy": "Location", "latitude": "Latitude",
                      "longitude": "Longitude", "cropsown_geo_point": "Map location"}


def test_no_label_carries_a_hint_and_paths_stay_on_the_register():
    for section_id in TAB_SECTIONS:
        for widget in widgets(sections()[section_id]):
            assert "(" not in widget["widget-label"], widget["widget-label"]
            paths = widget.get("widget-data-path")
            for path in (paths.values() if isinstance(paths, dict) else [paths] if paths else []):
                if isinstance(path, str):
                    assert path.startswith(REGISTER + "."), path
