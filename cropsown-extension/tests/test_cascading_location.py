"""Planning, Cluster and Cultivation cluster rows pick Region -> Zone -> Woreda -> Kebele as a cascade.

Those sections' Zone, Woreda and Kebele columns are marked with the column
above them; the staff UI's select reads the mark in the row dialog. Stored values, the
Master Data list and every other section are unchanged.
"""
from pathlib import Path
from seed_rows import sections, widgets

ROOT = Path(__file__).resolve().parents[2]
WIDGETS = ROOT / "ui/staff-ui/overrides/src/oan/widgets"
SECTIONS = ("cropsown_planning_details_section_01", "cropsown_cluster_details_section_01",
            "cropsown_cultivation_cluster_details_section_01")


def test_only_the_three_sections_location_columns_get_their_parent():
    parents = {"zone": "region", "woreda": "zone", "kebele": "woreda"}
    for section_id in SECTIONS:
        columns = {w["column-key"]: w for w in widgets(sections()[section_id]) if "column-key" in w}
        for key, parent in parents.items():
            assert columns[key]["widget"] == "select", (section_id, key)
            assert columns[key]["widget-data-source"]["dependsOn"] == "oan-parent-cell", (section_id, key)
            assert f"'oan-parent-column': '{parent}'" in str(columns[key]), (section_id, key)


def test_the_ui_select_reads_the_mark_and_is_registered():
    widget = (WIDGETS / "CascadingSelectWidget.tsx").read_text(encoding="utf-8")
    assert "const PARENT_COLUMN = 'oan-parent-column';" in widget
    assert "dependsOn: parentId" in widget and "-dlg-" in widget
    assert "<SelectWidget config={effective as never} />" in widget
    # until the level above is chosen, the level offers nothing ("Select" only)
    assert "if (!parentChosen) return { ...config, 'widget-data-source': { type: 'static', options: [] } };" in widget
    # the placeholder dependsOn is replaced in a row dialog and dropped anywhere else
    assert "const PARENT_PLACEHOLDER = 'oan-parent-cell';" in widget
    assert "dependsOn === PARENT_PLACEHOLDER ? { ...config, 'widget-data-source': source } : config" in widget
    register = (WIDGETS / "register.ts").read_text(encoding="utf-8")
    assert "widgetRegistry.register({ widget: 'select', component: CascadingSelectWidget as never });" in register
