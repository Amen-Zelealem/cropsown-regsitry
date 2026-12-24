"""The farmer's page lists the farmer's Crop Sown records, read-only."""

import json
from pathlib import Path

from seed_rows import rows

FARMER = "fa120001-0000-4000-8000-000000000001"
CROP_SOWN = "6b06a95a-9a6c-5a33-a33d-c1625716c59c"
TAB = "cropsown_farmer_crop_records_tab"
SECTION = "cropsown_farmer_crop_records_section_01"
DOMAIN = Path(__file__).resolve().parents[2] / "translation" / "domain.json"


def only(table, key, value):
    [row] = [r for r in rows(table) if r[key] == value]
    return row


def widgets(node):
    if isinstance(node, dict):
        if "widget" in node:
            yield node
        for child in node.values():
            yield from widgets(child)
    elif isinstance(node, list):
        for child in node:
            yield from widgets(child)


def table():
    schema = json.loads(only("g2p_register_sections", "section_id", SECTION)["section_ui_schema"])
    [found] = [w for w in widgets(schema) if w["widget"] == "dialog-table"]
    return schema, found


def test_the_farmer_register_has_a_crop_records_tab_after_the_farmer_tab():
    tab = only("g2p_register_ui_tabs", "tab_id", TAB)
    assert (tab["register_id"], tab["tab_label"]) == (FARMER, TAB)
    assert tab["is_active"] is True
    assert tab["tab_order"] > only("g2p_register_ui_tabs", "tab_id", "cropsown_farmer_tab")["tab_order"]
    binding = only("g2p_register_ui_tab_sections", "tab_id", TAB)
    assert (binding["register_id"], binding["section_id"]) == (FARMER, SECTION)


def test_the_section_lists_the_crop_sown_records_linked_to_the_farmer():
    section = only("g2p_register_sections", "section_id", SECTION)
    assert (section["register_id"], section["section_register_id"], section["is_list"]) == (FARMER, CROP_SOWN, True)
    crop_sown = only("g2p_register_definitions", "register_id", CROP_SOWN)
    assert crop_sown["master_register_id"] == FARMER
    assert table()[1]["widget-data-path"] == CROP_SOWN + ".records"


def test_the_section_is_read_only_and_in_no_intake_form():
    schema, found = table()
    assert schema["section-editable"] is False
    assert found["widget-readonly"] is True
    assert found["widget-data-operations"] == {"add": False, "edit": False, "remove": False}
    assert all(column["widget-readonly"] is True for column in found["widget-data-columns"])
    assert only("g2p_register_ui_tabs", "tab_id", TAB)["used_for_new_intake_form"] is False
    for intake in ("g2p_intake_form_ui_tab_sections", "g2p_intake_form_definitions"):
        assert SECTION not in json.dumps(rows(intake))


def test_the_columns_are_the_record_header_fields_and_codes_are_shown_as_words():
    columns = {c["column-key"]: c for c in table()[1]["widget-data-columns"]}
    assert list(columns) == ["crop_year", "production_season", "functional_record_id", "record_status"]
    assert columns["crop_year"]["widget-data-source"]["params"]["attribute_id"] == "CROP_YEAR"
    assert columns["production_season"]["widget-data-source"]["params"]["attribute_id"] == "CROP_SEASON"
    options = columns["record_status"]["widget-data-source"]["options"]
    assert {o["value"]: o["label"] for o in options} == {
        "ACTIVE": "Active", "INACTIVE": "Inactive", "ARCHIVED": "Archived"}


def test_every_label_of_the_tab_is_translated():
    found = table()[1]
    keys = {TAB, "cs_farmer_crop_records", "Crop records"}
    keys |= {c["widget-label"] for c in found["widget-data-columns"]}
    english = json.loads(DOMAIN.read_text(encoding="utf-8"))
    for row in rows("registry_languages"):
        messages = json.loads(row["domain_translation"])
        for key in keys:
            assert messages.get(key), (row["language_code"], key)
    for key in keys:
        assert english.get(key), key
    assert english[TAB] == english["cs_farmer_crop_records"] == "Crop records"


def test_the_record_number_is_a_link_to_the_record():
    found = table()[1]
    columns = {c["column-key"]: c for c in found["widget-data-columns"]}
    number = columns["functional_record_id"]
    # The one name a read-only table cell looks up in the widget registry.
    assert number["widget"] == "parent-lookup"
    # The record page's address is the register mnemonic in lower case.
    definition = only("g2p_register_definitions", "register_id", CROP_SOWN)
    assert number["oan-record-register"] == definition["register_mnemonic"].lower()
    assert number["oan-record-rows"] == found["widget-data-path"]
    assert [key for key, c in columns.items() if "oan-record-register" in c] == ["functional_record_id"]
