"""The record status header lets an approved change request close a record."""

import json

import pytest
from seed_rows import rows


def header_sections():
    return {r["section_id"]: (r["register_id"], json.loads(r["section_ui_schema"]))
            for r in rows("g2p_register_sections") if r["section_id"] == "cropsown_record_header"}


def test_each_header_binds_the_record_status_and_reason():
    sections = header_sections()
    assert set(sections) == {"cropsown_record_header"}
    for section_id, (register_id, schema) in sections.items():
        assert schema["section-editable"] is True and schema["section-id"] == section_id
        (widget,) = schema["panels"][0]["panels"][0]["widgets"]
        assert widget["widget"] == "header-section"
        assert widget["widget-data-path"]["status"] == register_id + ".record_status"
        assert widget["widget-data-path"]["statusReason"] == register_id + ".record_status_reason"
        labels = [o["label"] for o in widget["widget-field-config"]["status"]["data-source"]["options"]]
        assert labels == ["Active", "Inactive", "Archived"]


def test_the_platform_accepts_a_status_change_on_the_header():
    core = pytest.importorskip("openg2p_registry_core.services.g2p_change_request_section_payload_service")
    service = core.G2PChangeRequestSectionPayloadService.__new__(core.G2PChangeRequestSectionPayloadService)
    orm_fields = {"record_name", "record_status", "record_status_reason", "functional_record_id", "farmer_id"}
    for register_id, schema in header_sections().values():
        allowed = service.resolve_allowed_fields(schema, register_id, orm_fields)
        assert {"record_status", "record_status_reason"} <= allowed
        assert "farmer_id" not in allowed
