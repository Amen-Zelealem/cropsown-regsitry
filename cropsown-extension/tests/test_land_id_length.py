"""Land ID and Land ID (cluster) take at most 50 characters, the limit the Farmer register
puts on its Land ID. The staff form enforces it from the section metadata (widget-data-validation
maxLength), in every section that asks for a Land ID."""
from seed_rows import sections, widgets

LAND_ID_COLUMNS = {"land_id", "cluster_land_id"}


def land_id_widgets():
    found = []
    for schema in sections().values():
        if schema.get("section-editable") is False:
            continue  # only shows a stored Land ID, as the enumeration rows do
        for widget in widgets(schema):
            path = widget.get("widget-data-path")
            if (isinstance(path, str) and path.split(".")[-1] in LAND_ID_COLUMNS) or str(widget.get("widget-label", "")).startswith("Land ID"):
                found.append(widget)
    return found


def test_there_are_land_id_widgets():
    assert len(land_id_widgets()) >= 9


def test_every_land_id_widget_has_the_length_limit():
    missing = [w.get("column-key") or w.get("widget-id") for w in land_id_widgets()
               if w.get("widget-data-validation", {}).get("maxLength") != 50]
    assert missing == []


def test_the_not_blank_rule_stays():
    assert all(w["widget-data-validation"].get("pattern") == "\\S" for w in land_id_widgets())
