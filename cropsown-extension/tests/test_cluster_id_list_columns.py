import pytest
from seed_rows import sections, widgets


CLUSTER_TABLES = [
    ("cropsown_cluster_details_section_01", "cs_cluster_details_table", 7),
    ("cropsown_cultivation_cluster_details_section_01", "cs_cultivation_cluster_details_table", 7),
]

TABLES = [
    ("cropsown_cluster_details_section_01", "cs_cluster_details_table", 7),
    ("cropsown_cultivation_cluster_details_section_01", "cs_cultivation_cluster_details_table", 7),
    ("cropsown_cultivation_details_section_01", "cs_cultivation_details_table", 6),
    ("cropsown_planning_details_section_01", "cs_planning_details_table", 6),
]


@pytest.mark.parametrize(("section_id", "table_id", "visible_count"), CLUSTER_TABLES)
def test_cluster_id_is_read_only_and_visible_on_the_record(section_id, table_id, visible_count):
    section = sections()[section_id]
    [table] = [widget for widget in widgets(section) if widget.get("widget-id") == table_id]
    [cluster_id] = [column for column in table["widget-data-columns"] if column.get("column-key") == "cluster_id"]
    visible = table["widget-data-visible-columns"]
    assert cluster_id["widget-label"] == "Cluster ID"
    assert cluster_id["widget-readonly"] is True
    assert "cluster_id" in visible
    assert visible[visible.index("cluster_name") + 1] == "cluster_id"
    assert len(visible) == visible_count


@pytest.mark.parametrize(("section_id", "table_id", "_visible_count"), CLUSTER_TABLES)
def test_cluster_land_id_does_not_compare_against_first_crop_row(section_id, table_id, _visible_count):
    import re
    section = sections()[section_id]
    [table] = [widget for widget in widgets(section) if widget.get("widget-id") == table_id]
    [land_id] = [column for column in table["widget-data-columns"] if column.get("column-key") == "land_id"]
    validation = land_id["widget-data-validation"]
    assert "equals" not in validation
    assert validation.get("pattern") == r"\S"
    assert validation.get("patternMessage") == "validation_land_id"
    assert validation.get("maxLength") == 50
    # A cluster on the second land of the same intake is accepted.
    crop_rows = [{"land_id": "LAND-1"}, {"land_id": "LAND-2"}]
    cluster_land = crop_rows[1]["land_id"]
    assert re.search(validation["pattern"], cluster_land)
    assert len(cluster_land) <= validation["maxLength"]


@pytest.mark.parametrize(("section_id", "table_id", "visible_count"), TABLES)
def test_gregorian_season_dates_are_visible_in_table(section_id, table_id, visible_count):
    section = sections()[section_id]
    [table] = [widget for widget in widgets(section) if widget.get("widget-id") == table_id]
    columns = {column["column-key"]: column for column in table["widget-data-columns"]}
    visible = table["widget-data-visible-columns"]
    assert len(visible) == visible_count
    assert columns["start_gc"]["column-visible-in-table"] is True
    assert columns["end_gc"]["column-visible-in-table"] is True
    assert columns["start_gc"]["widget-data-format"]["dateFormat"] == "DD/MM/YYYY"
    assert columns["end_gc"]["widget-data-format"]["dateFormat"] == "DD/MM/YYYY"
    assert visible.index("end_gc") == visible.index("start_gc") + 1
    preceding = "season" if "season" in visible else "cluster_status"
    assert visible.index("start_gc") == visible.index(preceding) + 1
    assert "start_gc_ec" not in visible and "end_gc_ec" not in visible
