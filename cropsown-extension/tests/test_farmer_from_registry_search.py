"""A Farmer taken from the Farmer Registry's answer to Crop's asynchronous search.

The intake template turns the answer's farmer_reference block into the Farmer sections; the request sender
asks the Farmer Registry for a Farmer this registry does not hold. No network, no database."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment
from seed_rows import rows

PACKAGE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension"

REFERENCE = {
    "farmer_id": "FR-8137503625", "fan": "0000202611240001", "fin": None, "first_name": "Abebe",
    "middle_name": "Kebede", "last_name": "Tadesse", "gender": "Female", "birth_date": "1985-03-15",
    "language_spoken": "Amharic", "first_name_amh": "አበበ", "marital_status": "SINGLE", "disabled": False,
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


def test_the_identity_section_carries_the_marital_status_code():
    # An update of a known farmer is a change request on the identity section only, so the code the Farmer
    # Registry holds (its MARITAL_STATUS list) travels there, and the section shows it as a word.
    assert render(REFERENCE)["cs_farmer_identity"][0]["marital_status"] == "SINGLE"
    section = [r for r in rows("g2p_register_sections") if r["section_id"] == "cropsown_farmer_identity_section_01"][0]
    (widget,) = [w for p in json.loads(section["section_ui_schema"])["panels"] for q in p["panels"]
                 for w in q["widgets"] if w["widget-id"] == "marital_status"]
    assert widget["widget-data-path"].endswith(".marital_status")
    assert {o["value"]: o["label"] for o in widget["widget-data-source"]["options"]} == {
        "SINGLE": "Single", "MARRIED": "Married", "WIDOWED": "Widowed", "DIVORCED": "Divorced",
        "SEPARATED": "Separated", "UNKNOWN": "Unknown"}


def test_a_value_the_answer_lacks_is_left_out_but_false_is_kept():
    sections = render(REFERENCE)
    assert "fayda_fin" not in sections["cs_farmer_identity"][0]
    assert "email" not in sections["cs_farmer_contact"][0]
    assert sections["cs_farmer_socio_economic"][0]["disabled"] is False


def test_a_farmer_with_only_an_id_still_renders():
    sections = render({"farmer_id": "FR-0123456789"})
    assert sections["cs_farmer_identity"] == [{"functional_record_id": "FR-0123456789", "farmer_id": "FR-0123456789"}]
    assert all(rows == [{}] for name, rows in sections.items() if name != "cs_farmer_identity")


def test_seeded_rows_name_the_template_the_form_and_the_policy():
    documents = str(rows("g2p_registry_documents")) + str(rows("incoming_templates"))
    assert "crop_farmer_search_response_intake" in documents
    bindings = rows("g2p_registry_awe_policy_configurations")
    keys = [r["policy_key"] for r in bindings]
    approvals = (PACKAGE / "awe_meta_data/60_farmer_from_registry_auto_approve.sql").read_text(encoding="utf-8")
    for key in ("registry.intake_form.cropsown-farmer.auto-approve",
                "registry.change_request.cropsown-farmer.verified-update-skips-review"):
        assert key in keys and key in approvals
    # One binding per scope: the identity section's existing binding carries the verified-update policy.
    (binding,) = [r for r in bindings if r["awe_policy_config_id"] == "d7114c08-d44a-5977-a6b7-e3ca91ad582d"]
    assert binding["policy_key"] == "registry.change_request.cropsown-farmer.verified-update-skips-review"


class FakeClient:
    response = SimpleNamespace(status_code=200, json=lambda: {"message": {"ack_status": "ACK"}})

    def __init__(self, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, url, json=None):
        FakeClient.sent = (url, json)
        return FakeClient.response


@pytest.fixture
def sender(monkeypatch):
    from openg2p_registry_cropsown_extension.farmer_reference import request
    monkeypatch.setenv("REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL", "http://farmer/dci/async/search")
    lookup = SimpleNamespace(
        config=SimpleNamespace(timeout_seconds=1),
        build_request=lambda farmer_id, uid, fin=None, statuses=None: {"farmer": farmer_id, "statuses": statuses},
    )
    monkeypatch.setattr(request, "configured_lookup", lambda: lookup)
    monkeypatch.setattr(request.httpx, "AsyncClient", FakeClient)
    return request


def test_the_request_is_sent_to_the_async_search_and_acknowledged(sender):
    assert sender.enabled()
    assert asyncio.run(sender.request_farmer("FR-0123456789")) is True
    assert FakeClient.sent == ("http://farmer/dci/async/search", {"farmer": "FR-0123456789", "statuses": ("ACTIVE",)})


def test_a_refused_request_is_reported_not_raised(sender):
    FakeClient.response = SimpleNamespace(status_code=200, json=lambda: {"message": {"ack_status": "ERR", "error": {}}})
    assert asyncio.run(sender.request_farmer("FR-0123456789")) is False


def test_without_the_url_the_feature_is_off(monkeypatch):
    from openg2p_registry_cropsown_extension.farmer_reference import request
    monkeypatch.delenv("REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL", raising=False)
    assert request.enabled() is False


def test_the_profile_notice_goes_through_the_same_form_template_and_identity_section():
    seeded = str(rows("data_models")) + str(rows("incoming_model_semantic_patterns")) + str(rows("incoming_templates")) \
        + str(rows("incoming_model_register_semantic_patterns")) + str(rows("incoming_model_key_paths"))
    for expected in ("farmer-registry[.]farmer-profile[.]v1", "farmer_registry_search_response_form",
                     "cropsown_farmer_identity_section_01", "crop_farmer_search_response_intake_document",
                     "$.body.message.payload.farmer_reference.farmer_id", "G2PPassThroughEnricherService"):
        assert expected in seeded, expected


class _Gate:
    """farmer_gate with the register read, the setting and the request replaced."""

    def __init__(self, request, monkeypatch, local, enabled):
        self.asked = []

        async def local_farmer(session, farmer_id):
            return local

        async def request_farmer(farmer_id, fan=None, fin=None):
            self.asked.append((farmer_id, fan, fin))
            return True
        monkeypatch.setattr(request, "local_farmer", local_farmer)
        monkeypatch.setattr(request, "request_farmer", request_farmer)
        monkeypatch.setattr(request, "enabled", lambda: enabled)
        self.run = lambda *ids: asyncio.run(request.farmer_gate(None, "FR-0123456789", *ids))


def test_the_gate_asks_for_a_farmer_that_is_not_here_when_switched_on(sender, monkeypatch):
    gate = _Gate(sender, monkeypatch, None, True)
    assert "is being added from the Farmer Registry" in gate.run("0012 3456 7890 1234", None)
    assert gate.asked == [("FR-0123456789", "0012 3456 7890 1234", None)]


def test_the_gate_refuses_a_farmer_that_is_not_here_when_switched_off(sender, monkeypatch):
    gate = _Gate(sender, monkeypatch, None, False)
    assert "not switched on" in gate.run(None, None) and gate.asked == []


def test_the_gate_lets_a_farmer_through_whose_ids_agree_and_refuses_one_whose_ids_differ(sender, monkeypatch):
    gate = _Gate(sender, monkeypatch, ("0012345678901234", None, "ACTIVE"), True)
    assert gate.run("0012 3456 7890 1234", None) is None and gate.run(None, None) is None
    assert "does not belong to farmer FR-0123456789" in gate.run("9999999999999999", None)
    assert gate.asked == []


@pytest.mark.parametrize("enabled", [True, False])
def test_the_gate_refuses_an_inactive_local_farmer_without_asking_the_farmer_registry(sender, monkeypatch, enabled):
    gate = _Gate(sender, monkeypatch, ("0012345678901234", None, "INACTIVE"), enabled)
    message = gate.run("0012 3456 7890 1234", None)
    assert "FR-0123456789" in message and "inactive in the Farmer Registry" in message
    assert "being added" not in message and "not switched on" not in message
    assert gate.asked == []


class _Lookup:
    def __init__(self, outcome):
        self.outcome = outcome

    async def lookup(self, farmer_id, uid=None, *, fin=None):
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def _identity_problem(monkeypatch, outcome, *ids):
    from openg2p_registry_cropsown_extension.farmer_reference import request
    monkeypatch.setattr(request, "configured_lookup", lambda: _Lookup(outcome))
    return asyncio.run(request.registry_identity_problem("FR-0123456789", *ids))


from openg2p_registry_cropsown_extension.farmer_reference.profile import FarmerReferenceError  # noqa: E402


def test_a_fayda_id_the_farmer_registry_says_is_not_the_farmers_is_a_sentence_at_submit(monkeypatch):
    mismatch = FarmerReferenceError("FARMER_REFERENCE_IDENTITY_MISMATCH")
    text = _identity_problem(monkeypatch, mismatch, None, "123456789012")
    assert "belong to different farmers" in text and "FR-0123456789" in text


def test_an_inactive_farmer_in_the_farmer_registry_stops_submit(monkeypatch):
    inactive = FarmerReferenceError("FARMER_REFERENCE_SOURCE_INACTIVE")
    text = _identity_problem(monkeypatch, inactive, None, "123456789012")
    assert "FR-0123456789" in text and "inactive in the Farmer Registry" in text


@pytest.mark.parametrize("code", ["FARMER_REFERENCE_NOT_FOUND", "FARMER_REFERENCE_SOURCE_NOT_APPROVED",
                                  "FARMER_REFERENCE_LOOKUP_UNAVAILABLE",
                                  "FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED"])
def test_a_farmer_the_registry_has_not_got_or_cannot_answer_for_is_left_to_the_approval_check(monkeypatch, code):
    assert _identity_problem(monkeypatch, FarmerReferenceError(code), None, "123456789012") is None


def test_a_matching_fayda_id_passes_and_no_fayda_id_asks_nothing(monkeypatch):
    assert _identity_problem(monkeypatch, object(), None, "123456789012") is None
    from openg2p_registry_cropsown_extension.farmer_reference import request
    monkeypatch.setattr(request, "configured_lookup", lambda: pytest.fail("asked without a Fayda ID"))
    assert asyncio.run(request.registry_identity_problem("FR-0123456789", None, None)) is None
