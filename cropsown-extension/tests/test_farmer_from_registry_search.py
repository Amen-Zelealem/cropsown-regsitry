"""A Farmer taken from the Farmer Registry's signed search answer.

The intake template turns the answer's farmer_reference block into the Farmer sections; the approval gate and
Submit decide when a Farmer this registry does not hold is asked for. No network, no database."""
import asyncio
import json
import logging
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment
from seed_rows import rows
from farmer_approval_seed import _jsonlogic, bound_policy, policy_approvers, policy_stages, workflow_stages_for
from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import FarmerReferenceError

PACKAGE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension"

REFERENCE = {
    "farmer_id": "FR-8137503625", "fan": "0000202611240001", "first_name": "Abebe",
    "middle_name": "Kebede", "last_name": "Tadesse", "gender": "Female", "birth_date": "1985-03-15",
    "language_spoken": "Amharic", "first_name_amh": "አበበ", "estimated_age": 41, "marital_status": "SINGLE", "disabled": False,
    "income_sources": ["crop", "livestock"], "mobile_number": "912345678", "email": None,
    "latitude": 9.0054, "geo_lowest_level_value_id": "ET14010101", "geo_code_hierarchy_json": {"l0": "ET"},
}


def render(reference):
    environment = Environment()
    environment.filters["tojson"] = lambda value: json.dumps(value, ensure_ascii=False)
    template = (PACKAGE / "templates/crop_farmer_search_response_intake.j2").read_text(encoding="utf-8")
    return json.loads(environment.from_string(template).render(expanded={"farmer_reference": reference}))


def test_the_answer_fills_the_farmer_sections():
    sections = render(REFERENCE)
    assert set(sections) == {"cs_farmer_identity", "cs_farmer_personal", "cs_farmer_socio_economic",
                             "cs_farmer_contact", "cs_farmer_location"}
    identity = sections["cs_farmer_identity"][0]
    assert identity["farmer_id"] == "FR-8137503625"
    assert identity["fayda_fan_id"] == "0000202611240001"
    assert identity["date_of_birth"] == "1985-03-15"
    assert sections["cs_farmer_personal"][0]["first_name_amh"] == "አበበ"
    assert sections["cs_farmer_socio_economic"][0]["income_sources"] == ["crop", "livestock"]
    assert sections["cs_farmer_location"][0]["geo_lowest_level_value_id"] == "ET14010101"
    with_reg_date = render({**REFERENCE, "registration_date": "2019-04-12"})["cs_farmer_identity"][0]
    assert with_reg_date["registration_date"] == "2019-04-12"
    assert "registration_date" not in identity


def section_fields(section_id):
    """The fields a section shows: what the platform accepts in a change request on it."""
    (section,) = [r for r in rows("g2p_register_sections") if r["section_id"] == section_id]

    def paths(node):
        if isinstance(node, dict):
            if isinstance(node.get("widget-data-path"), str):
                yield node["widget-data-path"].rsplit(".", 1)[-1]
            node = list(node.values())
        for item in node if isinstance(node, list) else []:
            yield from paths(item)

    return set(paths(json.loads(section["section_ui_schema"])))


def test_a_changed_name_reaches_the_farmers_full_name():
    assert render(REFERENCE)["cs_farmer_identity"][0]["farmer_name"] == "Abebe Kebede Tadesse"
    without_middle = {**REFERENCE, "middle_name": None, "last_name": "Alemu"}
    assert render(without_middle)["cs_farmer_identity"][0]["farmer_name"] == "Abebe Alemu"
    padded = {**REFERENCE, "first_name": "Abebe ", "middle_name": "  ", "last_name": " Alemu"}
    assert render(padded)["cs_farmer_identity"][0]["farmer_name"] == "Abebe Alemu"
    too_long = {**REFERENCE, "first_name": "A" * 60, "last_name": "B" * 60}
    assert "farmer_name" not in render(too_long)["cs_farmer_identity"][0]


def test_the_record_title_takes_the_new_name_of_an_updated_farmer():
    from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_farmer import (
        G2PRegisterDomainServiceFarmer)

    stored = {"farmer_id": REFERENCE["farmer_id"], "farmer_name": "Abebe Kebede Alemu"}
    # Approval writes the change onto the stored row, then the platform rebuilds the title from the row.
    updated = {**stored, **render(REFERENCE)["cs_farmer_identity"][0]}
    assert G2PRegisterDomainServiceFarmer().construct_record_name(updated) == f"Abebe Kebede Tadesse {REFERENCE['farmer_id']}"


def test_an_inactive_farmer_is_added_inactive_with_the_reason_when_there_is_one():
    sections = render({**REFERENCE, "record_status": "INACTIVE", "record_status_reason": "Moved"})
    assert sections["cs_farmer_intake_status"] == [{"record_status": "INACTIVE", "record_status_reason": "Moved"}]
    # The status never travels on the identity section: a Farmer already here has its own status change request.
    assert "record_status" not in sections["cs_farmer_identity"][0]
    assert render({**REFERENCE, "record_status": "INACTIVE"})["cs_farmer_intake_status"] == [
        {"record_status": "INACTIVE"}]
    assert "cs_farmer_intake_status" not in render({**REFERENCE, "record_status": "ACTIVE"})


def test_the_intake_form_holds_every_section_the_template_can_send():
    form_sections = {r["section_id"] for r in rows("g2p_intake_form_ui_tab_sections")
                     if r["tab_id"] == "farmer_registry_search_response_tab"}
    mnemonics = {r["section_mnemonic"] for r in rows("g2p_register_sections") if r["section_id"] in form_sections}
    assert set(render({**REFERENCE, "record_status": "INACTIVE"})) == mnemonics


def test_the_identity_section_shows_every_field_the_template_puts_on_it():
    identity = render({**REFERENCE, "record_status": "ACTIVE", "registration_date": "2019-04-12"})["cs_farmer_identity"][0]
    # functional_record_id is removed from a change request before the section is checked.
    assert set(identity) - {"functional_record_id"} <= section_fields("cropsown_farmer_identity_section_01")


def test_the_identity_section_carries_the_marital_status_code():
    # An update of a known farmer is a change request on the identity section only, so the code the Farmer
    # Registry holds (its MARITAL_STATUS list) travels there, and the section shows its word from that list
    # (test_farmer_labels.py).
    assert render(REFERENCE)["cs_farmer_identity"][0]["marital_status"] == "SINGLE"
    section = [r for r in rows("g2p_register_sections") if r["section_id"] == "cropsown_farmer_identity_section_01"][0]
    (widget,) = [w for p in json.loads(section["section_ui_schema"])["panels"] for q in p["panels"]
                 for w in q["widgets"] if w["widget-id"] == "marital_status"]
    assert widget["widget-data-path"].endswith(".marital_status")


def test_the_identity_section_carries_the_estimated_age():
    assert render(REFERENCE)["cs_farmer_identity"][0]["estimated_age"] == 41
    section = [r for r in rows("g2p_register_sections") if r["section_id"] == "cropsown_farmer_identity_section_01"][0]
    (widget,) = [w for p in json.loads(section["section_ui_schema"])["panels"] for q in p["panels"]
                 for w in q["widgets"] if w["widget-id"] == "estimated_age"]
    assert widget["widget"] == "display"
    assert widget["widget-readonly"] is True
    assert widget["widget-data-path"].endswith(".estimated_age")


def test_a_value_the_answer_lacks_is_left_out_but_false_is_kept():
    sections = render(REFERENCE)
    assert "fayda_fin" not in sections["cs_farmer_identity"][0]
    assert "email" not in sections["cs_farmer_contact"][0]
    assert sections["cs_farmer_socio_economic"][0]["disabled"] is False


def test_a_farmer_with_only_an_id_still_renders():
    sections = render({"farmer_id": "FR-0123456789"})
    assert sections["cs_farmer_identity"] == [{"functional_record_id": "FR-0123456789", "farmer_id": "FR-0123456789"}]
    assert all(rows == [{}] for name, rows in sections.items() if name != "cs_farmer_identity")


def test_seeded_rows_route_farmer_changes_through_both_officer_stages():
    documents = str(rows("g2p_registry_documents")) + str(rows("incoming_templates"))
    assert "crop_farmer_search_response_intake" in documents
    expected = "registry.change_request.cropsown-farmer.default"
    sections = ("cropsown_farmer_identity_section_01", "cropsown_farmer_record_header")
    for section_id in sections:
        binding = bound_policy(section_id)
        assert binding["policy_key"] == expected
        assert binding["context_field_names"] is None
        stages = policy_stages(binding["policy_key"])
        assert [stage["stage_order"] for stage in stages] == [1, 2]
        assert all(stage["skip_if"] is None and stage["mode"] == "any-n" and stage["mode_value"] == 1
                   for stage in stages)
        approvers = policy_approvers(binding["policy_key"])
        assert set(approvers) == {1, 2}
        assert all(approvers[order] for order in (1, 2))
        assert len(workflow_stages_for(section_id)) == 2

    intake = "registry.intake_form.cropsown-farmer.auto-approve"
    (intake_binding,) = [row for row in rows("g2p_registry_awe_policy_configurations")
                         if row["policy_key"] == intake]
    assert intake_binding["intake_form_id"] == "farmer_registry_search_response_form"
    assert [stage["stage_order"] for stage in policy_stages(intake)] == [1, 2]
    intake_stages = policy_stages(intake)
    assert all(_jsonlogic(stage["skip_if"], {}) for stage in intake_stages)


def test_farmer_register_change_request_policies_have_no_skips_or_auto_approve_sections():
    farmer_register = "fa120001-0000-4000-8000-000000000001"
    farmer_sections = {row["section_id"] for row in rows("g2p_register_sections")
                       if row["register_id"] == farmer_register}
    bindings = [row for row in rows("g2p_registry_awe_policy_configurations")
                if row["register_id"] == farmer_register]
    policies = {row["policy_key"] for row in bindings if row["policy_type"] == "registry.change_request"
                and (row["section_id"] is None or row["section_id"] in farmer_sections)}
    for policy_key in policies:
        stages = policy_stages(policy_key)
        assert stages
        assert all(stage["skip_if"] is None for stage in stages)

    auto_fields = ("cr_auto_approve_for_bene_portal", "cr_auto_approve_for_agent_portal",
                   "cr_auto_approve_for_staff_portal", "cr_auto_approve_for_partner")
    for row in rows("g2p_register_sections"):
        if row["register_id"] == farmer_register:
            assert all(row[field] is False for field in auto_fields), row["section_id"]


def test_the_profile_notice_goes_through_the_same_form_template_and_identity_section():
    seeded = str(rows("data_models")) + str(rows("incoming_model_semantic_patterns")) + str(rows("incoming_templates")) \
        + str(rows("incoming_model_register_semantic_patterns")) + str(rows("incoming_model_key_paths"))
    for expected in ("farmer-registry[.]farmer-profile[.]v1", "farmer_registry_search_response_form",
                     "cropsown_farmer_identity_section_01", "crop_farmer_search_response_intake_document",
                     "$.body.message.payload.farmer_reference.farmer_id", "G2PPassThroughEnricherService"):
        assert expected in seeded, expected


def _service():
    from openg2p_registry_cropsown_extension.register_domain.services import crop_intake_service
    return crop_intake_service


class _Gate:
    """farmer_gate with the register read, the setting and the request replaced."""

    def __init__(self, monkeypatch, local, enabled, refusal=None, duplicate=False):
        intake = _service()
        self.asked = []
        self.queries = []
        self.responses = []

        def search(enricher, farmer_id, fan=None):
            self.queries.append((farmer_id, fan))
            if refusal:
                raise intake.FarmerReferenceError(refusal)
            if self.responses:
                value = self.responses.pop(0)
                if isinstance(value, Exception):
                    raise value
                return value
            return {"farmer_id": farmer_id or "FR-0123456789", "fan": fan}
        monkeypatch.setattr(intake.G2PFarmerRegistryEnricherService, "search", search)

        async def local_farmer(session, farmer_id):
            return local

        async def request_farmer(farmer_id):
            self.asked.append(farmer_id)
            return True
        monkeypatch.setattr(intake, "local_farmer", local_farmer)
        monkeypatch.setattr(intake, "request_farmer", request_farmer)
        monkeypatch.setattr(intake, "fetching_enabled", lambda: enabled)
        class Result:
            def first(inner):
                return ("other",) if duplicate else None
        class Session:
            async def execute(inner, query):
                return Result()
        self.run = lambda *ids, ask=True: asyncio.run(intake.farmer_gate(Session(), "FR-0123456789", *ids, ask=ask))


def test_the_gate_asks_for_a_farmer_that_is_not_here_when_switched_on(monkeypatch):
    gate = _Gate(monkeypatch, None, True)
    assert "is being added from the Farmer Registry" in gate.run("0012 3456 7890 1234")
    assert gate.asked == ["FR-0123456789"]


@pytest.mark.parametrize("refusal, reason", [
    ("FARMER_REFERENCE_NOT_FOUND", "No farmer with Farmer ID FR-0123456789 is in the Farmer Registry"),
    ("FARMER_REFERENCE_SOURCE_INACTIVE", "inactive in the Farmer Registry and cannot have an active crop record"),
    ("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", "The Farmer Registry could not be reached"),
])
def test_approval_gives_the_reason_the_farmer_cannot_be_fetched(monkeypatch, refusal, reason):
    gate = _Gate(monkeypatch, None, True, refusal)
    message = gate.run("0012 3456 7890 1234")
    assert reason in message and "being added" not in message and "0012" not in message
    assert gate.asked == []


def test_the_gate_refuses_a_farmer_that_is_not_here_when_switched_off(monkeypatch):
    gate = _Gate(monkeypatch, None, False)
    assert "not switched on" in gate.run(None) and gate.asked == []


def test_fetching_is_switched_on_by_the_search_url(monkeypatch):
    monkeypatch.delenv("REGISTRY_FARMER_REFERENCE_DCI_URL", raising=False)
    assert _service().fetching_enabled() is False
    assert asyncio.run(_service().request_farmer("FR-0123456789")) is False
    monkeypatch.setenv("REGISTRY_FARMER_REFERENCE_DCI_URL", "http://farmer/dci/registry/sync/search")
    assert _service().fetching_enabled() is True


def test_the_gate_lets_a_farmer_through_whose_ids_agree_and_refuses_one_whose_ids_differ(monkeypatch):
    gate = _Gate(monkeypatch, ("0012345678901234", "ACTIVE"), True)
    assert gate.run("0012 3456 7890 1234") is None and gate.run(None) is None
    assert "does not belong to farmer FR-0123456789" in gate.run("9999999999999999")
    assert gate.asked == []


@pytest.mark.parametrize("enabled", [True, False])
def test_the_gate_refuses_an_inactive_local_farmer_without_asking_the_farmer_registry(monkeypatch, enabled):
    gate = _Gate(monkeypatch, ("0012345678901234", "INACTIVE"), enabled)
    message = gate.run("0012 3456 7890 1234")
    assert "FR-0123456789" in message and "inactive in the Farmer Registry" in message
    assert "being added" not in message and "not switched on" not in message
    assert gate.asked == []


@pytest.mark.parametrize("fan, refused", [
    ("1234567890123456", False),
    ("1234 5678 9012 3456", False),
    ("9999999999999999", True),
])
def test_local_fan_decides_same_and_different_fan_without_registry_search(monkeypatch, fan, refused):
    gate = _Gate(monkeypatch, ("1234567890123456", "ACTIVE"), True)
    result = gate.run(fan)
    assert ("does not belong" in (result or "")) is refused
    assert not gate.queries


def test_another_active_local_farmer_with_the_fan_is_refused_without_registry_search(monkeypatch):
    gate = _Gate(monkeypatch, (None, "ACTIVE"), True, duplicate=True)
    assert "does not belong" in gate.run("1234567890123456")
    assert not gate.queries


@pytest.mark.parametrize("response, refused, count", [
    ({"farmer_id": "FR-0123456789", "fan": "1234567890123456"}, False, 1),
    ({"farmer_id": "FR-0000000002", "fan": "1234567890123456"}, True, 1),
    ({"farmer_id": "FR-0123456789", "fan": None}, False, 1),
])
def test_fan_registry_answer(response, refused, count, monkeypatch):
    gate = _Gate(monkeypatch, (None, "ACTIVE"), True)
    gate.responses = [response]
    result = gate.run("1234567890123456")
    assert ("does not belong" in (result or "")) is refused
    assert len(gate.queries) == count


@pytest.mark.parametrize("first", [
    "FARMER_REFERENCE_NOT_FOUND",
    "FARMER_REFERENCE_SOURCE_INACTIVE",
    "FARMER_REFERENCE_SOURCE_NOT_APPROVED",
])
@pytest.mark.parametrize("second, refused", [
    ({"farmer_id": "FR-0123456789", "fan": "9999999999999999"}, True),
    ({"farmer_id": "FR-0123456789", "fan": "1234567890123456"}, False),
    ({"farmer_id": "FR-0123456789", "fan": None}, False),
    (FarmerReferenceError("FARMER_REFERENCE_NOT_FOUND"), False),
])
def test_farmer_id_registry_followup(first, second, refused, monkeypatch):
    gate = _Gate(monkeypatch, (None, "ACTIVE"), True)
    gate.responses = [FarmerReferenceError(first), second]
    result = gate.run("1234567890123456")
    assert ("does not belong" in (result or "")) is refused
    assert gate.queries == [(None, "1234567890123456"), ("FR-0123456789", None)]


@pytest.mark.parametrize("code, reason", [
    ("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", "could not be reached"),
    ("FARMER_REFERENCE_RESPONSE_REJECTED", "could not be verified"),
])
@pytest.mark.parametrize("answer_no", [1, 2])
@pytest.mark.parametrize("ask", [True, False])
def test_unreachable_or_unverifiable_registry_answer_stops_search_and_only_holds_approval(
    monkeypatch, code, reason, answer_no, ask
):
    gate = _Gate(monkeypatch, (None, "ACTIVE"), True)
    failure = FarmerReferenceError(code)
    gate.responses = ([failure] if answer_no == 1 else [FarmerReferenceError("FARMER_REFERENCE_NOT_FOUND"), failure])
    result = gate.run("1234567890123456", ask=ask)
    assert len(gate.queries) == answer_no
    assert (reason in (result or "")) is ask


@pytest.mark.parametrize("duplicate, responses, ask", [
    (True, [], True),
    (False, [{"farmer_id": "FR-0000000002", "fan": "1234567890123456"}], True),
    (False, [FarmerReferenceError("FARMER_REFERENCE_NOT_FOUND"),
             {"farmer_id": "FR-0123456789", "fan": "9999999999999999"}], False),
    (False, [FarmerReferenceError("FARMER_REFERENCE_RESPONSE_REJECTED")], True),
    (False, [FarmerReferenceError("FARMER_REFERENCE_LOOKUP_UNAVAILABLE")], True),
])
def test_fan_and_other_farmer_id_are_absent_from_sentence_and_logs(
    monkeypatch, caplog, duplicate, responses, ask
):
    caplog.set_level(logging.DEBUG)
    gate = _Gate(monkeypatch, (None, "ACTIVE"), True, duplicate=duplicate)
    gate.responses = list(responses)
    result = gate.run("1234 5678 9012 3456", ask=ask) or ""
    assert result
    for secret in ("1234567890123456", "1234 5678 9012 3456", "9999999999999999", "FR-0000000002"):
        assert secret not in result
        assert secret not in caplog.text


def test_fetching_off_no_fan_and_no_registry_queries(monkeypatch):
    gate = _Gate(monkeypatch, (None, "ACTIVE"), False)
    assert gate.run(None) is None
    assert gate.run("   ") is None
    assert not gate.queries


def _identity_problem(monkeypatch, outcome, *ids):
    def search(self, farmer_id, fan=None):
        if isinstance(outcome, Exception):
            raise outcome
        return outcome
    monkeypatch.setattr(_service().G2PFarmerRegistryEnricherService, "search", search)
    return asyncio.run(_service().registry_identity_problem("FR-0123456789", *ids))


def test_a_fan_the_farmer_registry_says_is_not_the_farmers_is_a_sentence_at_submit(monkeypatch):
    mismatch = FarmerReferenceError("FARMER_REFERENCE_IDENTITY_MISMATCH")
    text = _identity_problem(monkeypatch, mismatch, "1234567890123456")
    assert "belong to different farmers" in text and "FR-0123456789" in text


def test_an_inactive_farmer_in_the_farmer_registry_stops_submit(monkeypatch):
    inactive = FarmerReferenceError("FARMER_REFERENCE_SOURCE_INACTIVE")
    text = _identity_problem(monkeypatch, inactive, "1234567890123456")
    assert "FR-0123456789" in text and "inactive in the Farmer Registry" in text


@pytest.mark.parametrize("code", ["FARMER_REFERENCE_NOT_FOUND", "FARMER_REFERENCE_SOURCE_NOT_APPROVED",
                                  "FARMER_REFERENCE_LOOKUP_UNAVAILABLE",
                                  "FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED"])
def test_a_farmer_the_registry_has_not_got_or_cannot_answer_for_is_left_to_the_approval_check(monkeypatch, code):
    assert _identity_problem(monkeypatch, FarmerReferenceError(code), "1234567890123456") is None


def test_a_matching_farmer_passes_and_one_without_a_fan_is_asked_too(monkeypatch):
    assert _identity_problem(monkeypatch, {}, "1234567890123456") is None
    inactive = FarmerReferenceError("FARMER_REFERENCE_SOURCE_INACTIVE")
    assert "inactive" in _identity_problem(monkeypatch, inactive, None)
