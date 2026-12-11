"""A Farmer taken from the Farmer Registry's answer to Crop's asynchronous search.

The intake template turns the answer's farmer_reference block into the Farmer sections; the request sender
asks the Farmer Registry for a Farmer this registry does not hold. No network, no database."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment

PACKAGE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension"

REFERENCE = {
    "farmer_id": "FR-8137503625", "fan": "0000202611240001", "fin": None, "first_name": "Abebe",
    "middle_name": "Kebede", "last_name": "Tadesse", "gender": "Female", "birth_date": "1985-03-15",
    "language_spoken": "Amharic", "first_name_amh": "አበበ", "marital_status": "single", "disabled": False,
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


def test_a_value_the_answer_lacks_is_left_out_but_false_is_kept():
    sections = render(REFERENCE)
    assert "fayda_fin" not in sections["cs_farmer_identity"][0]
    assert "email" not in sections["cs_farmer_contact"][0]
    assert sections["cs_farmer_socio_economic"][0]["disabled"] is False


def test_a_farmer_with_only_an_id_still_renders():
    sections = render({"farmer_id": "FR-0123456789"})
    assert sections["cs_farmer_identity"] == [{"functional_record_id": "FR-0123456789", "farmer_id": "FR-0123456789"}]
    assert all(rows == [{}] for name, rows in sections.items() if name != "cs_farmer_identity")


def test_seed_files_name_the_template_the_form_and_the_policy():
    seed = (PACKAGE / "meta_data/zz-oan/97v_farmer_from_registry_search.sql").read_text(encoding="utf-8")
    update = (PACKAGE / "meta_data/zz-oan/97w_farmer_update_from_registry.sql").read_text(encoding="utf-8")
    policies = (PACKAGE / "awe_meta_data/60_farmer_from_registry_auto_approve.sql").read_text(encoding="utf-8")
    assert "crop_farmer_search_response_intake.j2" in seed
    assert "registry.intake_form.cropsown-farmer.auto-approve" in seed and "registry.intake_form.cropsown-farmer.auto-approve" in policies
    assert "registry.change_request.cropsown-farmer.verified-update-skips-review" in update and "registry.change_request.cropsown-farmer.verified-update-skips-review" in policies
    # one binding per scope: the update seed repoints the identity section's existing binding, adding none
    assert "INSERT INTO \"public\".\"g2p_registry_awe_policy_configurations\"" not in update and "d7114c08-d44a-5977-a6b7-e3ca91ad582d" in update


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
    lookup = SimpleNamespace(config=SimpleNamespace(timeout_seconds=1),
                             build_request=lambda farmer_id, uid, fin=None: {"farmer": farmer_id})
    monkeypatch.setattr(request, "configured_lookup", lambda: lookup)
    monkeypatch.setattr(request.httpx, "AsyncClient", FakeClient)
    return request


def test_the_request_is_sent_to_the_async_search_and_acknowledged(sender):
    assert sender.enabled()
    assert asyncio.run(sender.request_farmer("FR-0123456789")) is True
    assert FakeClient.sent == ("http://farmer/dci/async/search", {"farmer": "FR-0123456789"})


def test_a_refused_request_is_reported_not_raised(sender):
    FakeClient.response = SimpleNamespace(status_code=200, json=lambda: {"message": {"ack_status": "ERR", "error": {}}})
    assert asyncio.run(sender.request_farmer("FR-0123456789")) is False


def test_without_the_url_the_feature_is_off(monkeypatch):
    from openg2p_registry_cropsown_extension.farmer_reference import request
    monkeypatch.delenv("REGISTRY_FARMER_REFERENCE_ASYNC_SEARCH_URL", raising=False)
    assert request.enabled() is False


def test_the_profile_notice_goes_through_the_same_form_template_and_identity_section():
    notice = (PACKAGE / "meta_data/zz-oan/97x_farmer_profile_notice.sql").read_text(encoding="utf-8")
    assert "farmer-registry[.]farmer-profile[.]v1" in notice
    assert "farmer_registry_search_response_form" in notice            # ADD: the same intake form
    assert "cropsown_farmer_identity_section_01" in notice             # UPDATE: the same section
    assert "crop_farmer_search_response_intake_document" in notice     # the same template
    assert "$.body.message.payload.farmer_reference.farmer_id" in notice and "G2PPassThroughEnricherService" in notice
    assert "awe_policy_configurations" not in notice                   # approval stays with 97v and 97w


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
    gate = _Gate(sender, monkeypatch, ("0012345678901234", None), True)
    assert gate.run("0012 3456 7890 1234", None) is None and gate.run(None, None) is None
    assert "does not belong to farmer FR-0123456789" in gate.run("9999999999999999", None)
    assert gate.asked == []
