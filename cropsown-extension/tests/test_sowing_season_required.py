"""Sowing rows: Season (Independent) and Season (cluster) (Clustered) are required while
they are shown, by a `require` rule with the column's own show condition."""
from openg2p_registry_cropsown_extension.required_fields import widget_state
from seed_rows import sections, widgets

def test_the_two_sowing_season_columns_are_required_while_shown():
    found = {w["column-key"]: w for w in widgets(sections()["cropsown_sowing_details_section_01"])
             if w.get("column-key") in ("season", "cluster_season")}
    assert set(found) == {"season", "cluster_season"}
    for node in found.values():
        rules = {a["action"]: a["condition"] for a in node["widget-data-options"]["actions"]}
        assert rules["require"] == rules["show"]


def column(value):
    rule = {"field": "cluster_status", "operator": "contains", "value": value}
    return {"widget": "select", "column-key": "x",
            "widget-data-options": {"actions": [{"action": "show", "condition": rule},
                                                {"action": "require", "condition": rule}]}}


def test_each_season_is_required_only_on_its_own_side():
    season, cluster_season = column("INDEPENDENT"), column("CLUSTERED")
    assert widget_state(season, {"cluster_status": ["INDEPENDENT"]}) == (True, True)
    assert widget_state(cluster_season, {"cluster_status": ["INDEPENDENT"]}) == (False, False)
    assert widget_state(cluster_season, {"cluster_status": ["CLUSTERED"]}) == (True, True)
    assert widget_state(season, {"cluster_status": ["INDEPENDENT", "CLUSTERED"]}) == (True, True)
    assert widget_state(cluster_season, {"cluster_status": ["INDEPENDENT", "CLUSTERED"]}) == (True, True)
    assert widget_state(season, {}) == (False, False)  # no status chosen: neither
