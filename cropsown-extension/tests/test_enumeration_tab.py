"""The crop record's Enumeration tab: who entered and approved each row of each stage, read-only."""

import asyncio
import importlib
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from seed_rows import rows, translations, widgets

CROP_SOWN = "6b06a95a-9a6c-5a33-a33d-c1625716c59c"
TAB = "cropsown_enumeration_tab"
PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
DOMAIN = Path(__file__).resolve().parents[2] / "translation" / "domain.json"
# In crop stage order; Sowing and Harvest keep their cluster on the row. Infestation has no surveyor (da_name).
STAGES = ["Planning", "Cluster", "Cultivation", "CultivationCluster", "Sowing", "Infestation", "Harvest"]
# What tells the rows apart: a clustered Sowing or Harvest row has its land in cluster_land_id, a cluster table its
# crop in primary_commodity.
ROW = {
    "Planning": {"land_id": "Land ID", "commodity": "Crop"},
    "Cluster": {"land_id": "Land ID", "primary_commodity": "Crop"},
    "Cultivation": {"land_id": "Land ID", "commodity": "Crop"},
    "CultivationCluster": {"land_id": "Land ID", "primary_commodity": "Crop"},
    "Sowing": {"land_id": "Land ID", "cluster_land_id": "Land ID (cluster)", "commodity": "Crop"},
    "Infestation": {"land_id": "Land ID", "commodity": "Crop", "infestation_type": "Type of infestation"},
    "Harvest": {"land_id": "Land ID", "cluster_land_id": "Land ID (cluster)", "commodity": "Crop"},
}
COLUMNS = {"created_by": "Entered by", "created_at": "Entered on", "last_approved_by": "Approved by",
           "last_approved_at": "Approved on", "da_name": "Collected by"}


def bound(tab_id):
    wanted = {r["section_id"]: r["section_order"] for r in rows("g2p_register_ui_tab_sections") if r["tab_id"] == tab_id}
    found = [r for r in rows("g2p_register_sections") if r["section_id"] in wanted]
    assert len(found) == len(wanted), sorted(set(wanted) - {r["section_id"] for r in found})
    return sorted(found, key=lambda r: wanted[r["section_id"]])


def table(section):
    [found] = [w for w in widgets(json.loads(section["section_ui_schema"])) if w.get("widget") == "dialog-table"]
    return found


def test_the_tab_is_the_last_of_the_crop_record_and_not_for_new_intake():
    tabs = {r["tab_id"]: r for r in rows("g2p_register_ui_tabs") if r["register_id"] == CROP_SOWN}
    tab = tabs[TAB]
    assert (tab["tab_label"], tab["is_active"], tab["used_for_new_intake_form"]) == (TAB, True, False)
    assert tab["tab_order"] == max(t["tab_order"] for t in tabs.values())


def test_every_stage_and_cluster_register_has_one_section_in_stage_order():
    names = {r["register_id"]: r["register_mnemonic"] for r in rows("g2p_register_definitions")}
    sections = bound(TAB)
    assert [names[s["section_register_id"]] for s in sections] == STAGES
    for section in sections:
        assert (section["register_id"], section["is_list"]) == (CROP_SOWN, True)
        assert table(section)["widget-data-path"] == section["section_register_id"] + ".records"


def test_the_columns_and_their_labels():
    for stage, section in zip(STAGES, bound(TAB), strict=True):
        shown = [(c["column-key"], c["widget-label"]) for c in table(section)["widget-data-columns"]]
        columns = {key: label for key, label in COLUMNS.items() if (stage, key) != ("Infestation", "da_name")}
        assert shown == [*ROW[stage].items(), *columns.items()], stage


def test_the_crop_is_shown_by_its_name_from_the_list_of_the_stage_tab():
    stages = {r["section_register_id"]: r for r in rows("g2p_register_sections") if r["section_mnemonic"].endswith("_details")}
    for section in bound(TAB):
        [crop] = [c for c in table(section)["widget-data-columns"] if c["widget-label"] == "Crop"]
        [entered] = [c for c in table(stages[section["section_register_id"]])["widget-data-columns"]
                     if c["column-key"] == crop["column-key"]]
        assert crop["widget"] == entered["widget"] == "select"  # the only read-only cell that shows a list's words
        assert crop["widget-data-source"] == entered["widget-data-source"]


def test_the_type_of_infestation_is_shown_by_its_name_and_the_infestation_section_stays_without_who_entered_it():
    [section] = [s for s in bound(TAB) if s["section_mnemonic"] == "cs_infestation_enumeration"]
    [details] = [r for r in rows("g2p_register_sections") if r["section_mnemonic"] == "cs_infestation_details"]
    assert section["section_register_id"] == details["section_register_id"]
    entered = {c["column-key"]: c for c in table(details)["widget-data-columns"]}
    for column in table(section)["widget-data-columns"]:
        if column["column-key"] in ("commodity", "infestation_type"):
            assert column["widget-data-source"] == entered[column["column-key"]]["widget-data-source"]
    assert not {*COLUMNS} & {*entered}


def change_request(section, **changes):
    """What the platform's change request service says to a request sent straight to it, without the screen."""
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_core.schemas.change_request import ChangePayload
    from openg2p_registry_core.services import G2PChangeRequestSectionPayloadService
    from openg2p_registry_core.services.g2p_register_change_request_service import G2PRegisterChangeRequestService

    [definition] = [SimpleNamespace(**r) for r in rows("g2p_register_definitions")
                    if r["register_id"] == section["section_register_id"]]
    seeded = SimpleNamespace(**{**section, "section_ui_schema": json.loads(section["section_ui_schema"])})
    row = ChangePayload(edit_action="UPDATE", internal_record_id="row-1", **changes)
    payload = SimpleNamespace(
        register_id=section["register_id"], section_id=section["section_id"], internal_record_id="record-1",
        section_register_id=section["section_register_id"], change_payload=[row], documents=None)
    session = SimpleNamespace(get=AsyncMock(return_value=definition), execute=AsyncMock(
        return_value=SimpleNamespace(scalar_one=lambda: 0)))
    model = importlib.import_module(PACKAGE + ".register_domain.models")
    with patch.dict(sys.modules, {"openg2p_registry_extensions.register_domain.models": model}), patch.object(
            G2PChangeRequestSectionPayloadService, "get_component", return_value=G2PChangeRequestSectionPayloadService()):
        asyncio.run(G2PRegisterChangeRequestService().validate_change_request_creation(
            payload, SimpleNamespace(register_purpose="REGISTER"), seeded, definition, session))


@pytest.mark.parametrize("stage", range(len(STAGES)), ids=STAGES)
@pytest.mark.parametrize("field", ["land_id", *COLUMNS])
def test_the_server_refuses_a_change_request_for_a_section_of_the_tab(stage, field):
    errors = pytest.importorskip("openg2p_registry_core.errors")
    with pytest.raises(errors.G2PRegistryException) as refused:
        change_request(bound(TAB)[stage], **{field: "Hana Tesfaye"})
    assert "section is not editable" in refused.value.message


@pytest.mark.parametrize("name", ["planning", "cluster", "cultivation", "cultivation_cluster", "sowing", "infestation",
                                  "harvest"])
def test_the_server_refuses_who_entered_a_row_through_the_section_of_its_stage(name):
    errors = pytest.importorskip("openg2p_registry_core.errors")
    [section] = [r for r in rows("g2p_register_sections") if r["section_mnemonic"] == f"cs_{name}_details"]
    change_request(section, land_id="L1")
    for field in COLUMNS:
        if (name, field) == ("infestation", "da_name"):
            continue  # no such column: the platform drops it
        with pytest.raises(errors.G2PRegistryException) as refused:
            change_request(section, land_id="L1", **{field: "Hana Tesfaye"})
        assert f"fields not allowed by section '{section['section_id']}': row 0: {field}" in refused.value.message


@pytest.mark.parametrize("header", ["cs_record_header", "cs_farmer_record_header"])
def test_a_record_header_changes_the_status_and_not_who_entered_or_approved_the_record(header):
    """The server allows what the header binds, read-only on the screen or not, so the header binds none of the four."""
    errors = pytest.importorskip("openg2p_registry_core.errors")
    [section] = [r for r in rows("g2p_register_sections") if r["section_mnemonic"] == header]
    [found] = widgets(json.loads(section["section_ui_schema"]))
    status = {"record_status": "INACTIVE", "record_status_reason": "Moved away"}
    # What the screen sends on a status change: every field that the header binds, under its column name.
    sent = {path.split(".")[1]: "as stored" for path in found["widget-data-path"].values()
            if not path.endswith(".record_image_url")}
    change_request(section, **{**sent, **status})
    change_request(section, **status)
    for field, value in {"created_by": "Hana Tesfaye", "created_at": "2020-01-01T00:00:00",
                         "last_approved_by": "Hana Tesfaye", "last_approved_at": "2020-01-01T00:00:00"}.items():
        with pytest.raises(errors.G2PRegistryException) as refused:
            change_request(section, **{**sent, **status, field: value})
        assert f"fields not allowed by section '{section['section_id']}': row 0: {field}" in refused.value.message


def test_nothing_in_the_tab_can_be_edited():
    """section-editable false makes the server refuse a change request for the section, too."""
    for section in bound(TAB):
        schema, found = json.loads(section["section_ui_schema"]), table(section)
        assert schema["section-editable"] is False
        assert found["widget-readonly"] is True and found["widget-required"] is False
        assert found["widget-data-operations"] == {"add": False, "edit": False, "remove": False}
        assert all(c["widget-readonly"] is True for c in found["widget-data-columns"])
        assert section["section_weightage"] == 0  # no part in the completion score


def test_the_sections_are_in_no_intake_form_and_leave_its_history_alone():
    ours = {s["section_id"] for s in bound(TAB)}
    registered = [r["section_id"] for r in rows("g2p_register_ui_tab_sections")]
    # The platform reads the one tab of a section; a section in two tabs is an error there.
    assert len(registered) == len(set(registered))
    by_id = {r["section_id"]: r for r in rows("g2p_register_sections")}
    ours_registers = {by_id[s]["section_register_id"] for s in ours}
    for row in rows("g2p_intake_form_ui_tab_sections"):
        assert row["section_id"] not in ours
        # An intake section without a register tab of its own is matched by its register: two
        # candidates would leave its rows without history.
        if by_id[row["section_id"]]["section_register_id"] in ours_registers:
            assert row["section_id"] in registered, row["section_id"]


@pytest.mark.parametrize("column", ["created_by", "last_approved_by"])
def test_the_stored_word_system_is_shown_in_words(column):
    for section in bound(TAB):
        [found] = [c for c in table(section)["widget-data-columns"] if c["column-key"] == column]
        assert found["widget"] == "select"
        [option] = found["widget-data-source"]["options"]
        assert option["value"] == "system"
        assert translations()[option["label"]] == option["label"] != "system"


def test_every_text_of_the_tab_is_translated():
    keys = {TAB}
    for section in bound(TAB):
        keys |= {section["section_mnemonic"], json.loads(section["section_ui_schema"])["section-title"]}
        for column in table(section)["widget-data-columns"]:
            keys |= {column["widget-label"]}
            keys |= {o["label"] for o in column.get("widget-data-source", {}).get("options", [])}
    english = json.loads(DOMAIN.read_text(encoding="utf-8"))
    for language in rows("registry_languages"):
        messages = json.loads(language["domain_translation"])
        assert not [k for k in sorted(keys) if not messages.get(k)], language["language_code"]
    assert not [k for k in sorted(keys) if not english.get(k)]
    assert english[TAB] == "Enumeration"
