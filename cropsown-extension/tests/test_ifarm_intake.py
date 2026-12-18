"""iFarm activities through the Partner API: the seeded data model, its patterns and its template."""
import json
import re
from datetime import datetime
from pathlib import Path

import pytest
from jinja2 import ChainableUndefined, Environment, Undefined
from jinja2.exceptions import UndefinedError
from seed_rows import rows

ROOT = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension"
MODEL = "ifarm_to_crop_intake"
SCHEMA = "ifarm.datashare.farm-management.v1"
SECTIONS = {
    "planning": ["cs_intake_season", "cs_planning_details", "cs_cluster_details"],
    "cultivation": ["cs_common_intake_season", "cs_cultivation_details", "cs_cultivation_cluster_details"],
    "sowing": ["cs_common_intake_season", "cs_sowing_details", "cs_infestation_details"],
    "harvesting": ["cs_common_intake_season", "cs_harvest_details"],
}


def render(payload, undefined=ChainableUndefined):
    source = (ROOT / "templates/ifarm_to_crop_intake.j2").read_text(encoding="utf-8")
    return json.loads(Environment(undefined=undefined).from_string(source).render(expanded=payload))


def activity(share_id, farmer=None):
    record = {name: [{"land_id": "P1", "note": 'a "quoted"\nline'}] for name in SECTIONS.get(share_id, [])}
    record["crop_farmer_lookup"] = [farmer or {"farmer_id": "FR-0000000001", "fayda_id": "1234567890123456"}]
    return {"schema": SCHEMA, "share_id": share_id, "record": record}


def seeded(table):
    return [row for row in rows(table) if row.get("data_model_id") == MODEL]


@pytest.mark.parametrize("undefined", [Undefined, ChainableUndefined])
@pytest.mark.parametrize("share_id", SECTIONS)
def test_every_section_reaches_its_form_unchanged(share_id, undefined):
    sent = activity(share_id)
    made = render(sent, undefined)
    assert set(made) == {"crop_farmer_lookup", *SECTIONS[share_id]}
    assert all(made[name] == sent["record"][name] for name in SECTIONS[share_id])
    assert made["crop_farmer_lookup"][0]["lifecycle_stage"] == share_id.upper()


@pytest.mark.parametrize(("fayda", "fin", "fan"), [
    ("123456789012", "123456789012", None), ("1234 5678 9012 3456", None, "1234567890123456"), (None, None, None)])
def test_fayda_id_is_a_fin_or_a_fan_by_its_length(fayda, fin, fan):
    lookup = render(activity("sowing", {"farmer_id": "FR-0000000001", "fayda_id": fayda}))["crop_farmer_lookup"][0]
    assert (lookup["fayda_fin"], lookup["fayda_fan_id"]) == (fin, fan) and "fayda_id" not in lookup


@pytest.mark.parametrize(("payload", "message"), [
    (activity("grazing"), "Unknown iFarm share_id: grazing"),
    (activity("sowing", {"fayda_id": "123456789012"}), "no Farmer ID")])
def test_an_activity_the_form_cannot_take_says_why(payload, message):
    with pytest.raises(UndefinedError, match=message):
        render(payload)


def test_each_activity_type_matches_one_form():
    forms = {row["semantic_pattern_id"]: row for row in seeded("incoming_model_semantic_patterns")}
    for share_id in SECTIONS:
        matched = [row for row in forms.values()
                   if re.fullmatch(row["pattern_for_intake_form"].split("=>")[1], share_id)]
        assert [row["semantic_pattern_id"] for row in matched] == [f"{MODEL}_{share_id}_pattern"]
        assert re.fullmatch(matched[0]["pattern_for_register"].split("=>")[1], SCHEMA)
    assert len({row["intake_form_id"] for row in forms.values()}) == len(forms) == len(SECTIONS)


def test_signature_is_checked_over_the_payload_and_the_template_exists():
    (keys,) = seeded("incoming_model_key_paths")
    assert keys["key_path_for_signature_payload"] == "$.body.message.payload"
    assert keys["key_path_for_signature"] == "$.body.header.signature"
    (template,) = seeded("incoming_templates")
    (document,) = [r for r in rows("g2p_registry_documents") if r["document_id"] == template["template_document_id"]]
    assert (ROOT / "templates" / document["document_store_id"]).is_file()


def test_the_partner_api_can_write_its_reply():
    # Without a reply template the platform stores the message, then answers HTTP 500, so it is sent for ever.
    (model,) = seeded("data_models")
    documents = {row["document_id"]: row["source_filename"] for row in rows("g2p_registry_documents")}
    source = (ROOT / "templates" / documents[model["response_template_document_id"]]).read_text(encoding="utf-8")
    reply = json.loads(Environment().from_string(source).render(expanded={
        "response_header": {"request_id": "", "response_status": "SUCCESS", "response_error_code": "",
                            "response_error_message": "", "response_timestamp": datetime(2026, 1, 1)},
        "response_body": {"response_payload": {"correlation_id": "abc"}}}))
    assert reply["response_header"]["response_status"] == "SUCCESS"
    assert reply["response_body"]["response_payload"]["correlation_id"] == "abc"
