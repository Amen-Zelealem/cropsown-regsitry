"""The land and the crop of a Crop planning row have a Latitude and Longitude instead of a typed GPS coordinate.

The land's come with the land from the Farmer Registry or an earlier record, without a map. The crop's are filled by
the Crop location map (GeoPointWidget table-row mode). gps_coordinate stays in the database.
"""
import json
from pathlib import Path
from seed_rows import sections, widgets

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "cropsown-extension/src/openg2p_registry_cropsown_extension"
WIDGETS = ROOT / "ui/staff-ui/overrides/src/oan/widgets"


def test_the_planning_table_has_a_map_for_the_crop_only():
    columns = {w["column-key"]: w for w in widgets(sections()["cropsown_planning_details_section_01"])
               if "column-key" in w}
    assert "gps_coordinate" not in columns
    for key in ("crop_map_location", "latitude", "longitude", "crop_latitude", "crop_longitude"):
        assert key in columns, key
    # they come with the land or from the map; they are never typed into
    for key in ("latitude", "longitude", "crop_latitude", "crop_longitude"):
        assert columns[key]["widget-readonly"] is True, key
    for other in ("cropsown_cluster_details_section_01", "cropsown_cultivation_cluster_details_section_01"):
        assert "oan-row-paths" not in str(sections()[other]), other


def test_the_land_of_a_row_has_no_map_but_keeps_its_filled_latitude_and_longitude():
    for stage in ("planning", "cultivation", "sowing", "harvest"):
        table, = [w for w in widgets(sections()[f"cropsown_{stage}_details_section_01"])
                  if w.get("widget") == "dialog-table"]
        columns = {column["column-key"]: column for column in table["widget-data-columns"]}
        maps = [key for key, column in columns.items() if column["widget"] == "oan-geo-point"]
        assert maps == (["crop_map_location"] if stage in ("planning", "cultivation") else []), stage
        for key in ("latitude", "longitude"):
            assert (columns[key]["oan-fill"], columns[key]["widget-readonly"]) == ("land", True), (stage, key)


def test_the_planning_model_keeps_gps_and_adds_latitude_and_longitude():
    model = (PACKAGE / "register_domain/models/planning.py").read_text(encoding="utf-8")
    for column in ("gps_coordinate", "latitude", "longitude", "crop_latitude", "crop_longitude"):
        assert f"    {column}: Mapped[str] = mapped_column(String, nullable=True)" in model
    transitions = json.loads((ROOT / "reference/metadata-transitions.json").read_text(encoding="utf-8"))
    assert {"from_section": "cropsown_planning_details_section_01", "path": "gps_coordinate",
            "mechanism": "retired_field", "replaced_by": "latitude"}.items() <= next(
        t for t in transitions["transitions"] if t.get("path") == "gps_coordinate").items()


def test_odk_and_file_import_fill_the_planning_latitude_and_longitude():
    odk = (PACKAGE / "templates/odk_to_crop_intake.j2").read_text(encoding="utf-8")
    planning = odk.split('"cs_planning_details"')[1]
    assert ('"latitude": {{ (p_lat) | trim | tojson }}' in planning
            and '"longitude": {{ (p_lon) | trim | tojson }}' in planning)
    assert "p_gps_str" not in odk
    imported = (PACKAGE / "templates/crop_file_import_planning_intake.j2").read_text(encoding="utf-8")
    assert "record.update({'latitude': latitude | string, 'longitude': longitude | string})" in imported


def test_the_map_has_a_table_row_mode():
    widget = (WIDGETS / "GeoPointWidget.tsx").read_text(encoding="utf-8")
    assert "export function rowMode(config: Config): RowMode | null" in widget
    assert "config['oan-row-paths']" in widget and "'-dlg-'" in widget
    assert "rowPatch[cell] = entry ? entry.level_value_id : null;" in widget
    assert "{!row && (" in widget  # no coordinate boxes of its own in a table row
    assert ".dialog-table-field:has(.oan-geo-row) { grid-column: 1 / -1; }" in widget  # full row
    cascade = (WIDGETS / "CascadingSelectWidget.tsx").read_text(encoding="utf-8")
    # a level set together with its parent (by the map) is kept
    assert "before.own === ownValue" in cascade


def test_the_map_fills_the_coordinates_from_the_device_only_and_keeps_them_whole():
    widget = (WIDGETS / "GeoPointWidget.tsx").read_text(encoding="utf-8")
    # both fields are read-only and the map has no click-to-pin
    assert '<input type="text" readOnly value={shown(paths[key])} />' in widget
    assert "onChange" not in widget
    assert "const onPointerUp = () => {" in widget and "void pin(unproject(" not in widget
    # the device value is written whole, never rounded to seven places
    assert "write({ latitude: point.lat, longitude: point.lon," in widget
    assert "round(point.lat" not in widget and "round(point.lon" not in widget
    # the button sits beside the fields, and a refusal says how to try again
    assert "{!readonly && locateButton}" in widget
    for key in ("oan_map_location_refused", "oan_map_location_timeout", "oan_map_no_location"):
        assert "choose Use my location to try again" in widget.split(f"{key}:")[1].split("',")[0], key
    assert "error.code === error.PERMISSION_DENIED" in widget


def test_submissions_open_in_list_view():
    page = (ROOT / "ui/staff-ui/overrides/src/app/[locale]/intake-form/[type]/page.tsx").read_text(encoding="utf-8")
    assert 'defaultView="list"' in page and 'defaultView="card"' not in page


def test_every_map_takes_any_place_on_earth():
    """The department's check: latitude -12.3456789, longitude -123.4567891 is kept (not an Ethiopia-only map)."""
    maps = [w for schema in sections().values() for w in widgets(schema) if w.get("widget") == "oan-geo-point"]
    assert len(maps) == 3
    for found in maps:
        south, west = found["widget-data-format"]["bounds"][0]
        north, east = found["widget-data-format"]["bounds"][1]
        assert (south, west, north, east) == (-90, -180, 90, 180), found.get("widget-id") or found.get("column-key")
        assert south <= -12.3456789 <= north and west <= -123.4567891 <= east
