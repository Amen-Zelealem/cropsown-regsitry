"""The iFarm enricher: a Fayda ID becomes the farmer's Farmer ID before the template runs."""
import copy
import importlib
import json
from pathlib import Path

import pytest
from jinja2 import ChainableUndefined, Environment
from seed_rows import rows

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services import (  # noqa: E402
    g2p_ifarm_enricher_services as enricher,
)
from openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import (  # noqa: E402,E501
    FarmerReferenceError,
    G2PFarmerRegistryEnricherService,
)

ROOT = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension"
FAN, FIN, FARMER = "1234567890123456", "123456789012", "FR-0000000007"


def activity(**farmer):
    return {"schema": "ifarm.datashare.farm-management.v1", "share_id": "sowing", "event_id": "e1",
            "record": {"crop_farmer_lookup": [farmer],
                       "cs_common_intake_season": [{"crop_year": "2026", "production_season": "SEASON_MEHER"}],
                       "cs_sowing_details": [{"land_id": "P1", "area_sown": "1.4"}]}}


class Lookup:
    def __init__(self, answer=FARMER):
        self.calls, self.answer = [], answer

    def __call__(self, fan):
        self.calls.append(fan)
        return self.answer


def farmer_of(data):
    return data["record"]["crop_farmer_lookup"][0]


class Session:
    """Answers the enricher's one query: an earlier event of the activity that is an intake."""

    def __init__(self, earlier=None):
        self.earlier, self.queries = earlier, []

    def scalar(self, query):
        self.queries.append(query)
        return self.earlier


@pytest.fixture(autouse=True)
def kebele_codes(tmp_path, monkeypatch):
    table = tmp_path / "kebele_codes.csv"
    table.write_text("old_code,kebele,woreda,zone,region,legacy_woreda,legacy_zone,legacy_region\n"
                     "010201101001,10201101001,10201,ET0102,ET01,,,\n", encoding="utf-8")
    monkeypatch.setenv("REGISTRY_IFARM_KEBELE_CODES", str(table))
    enricher.ifarm_codes.kebele_codes.cache_clear()
    yield
    enricher.ifarm_codes.kebele_codes.cache_clear()


def test_a_farmer_id_sent_by_ifarm_is_kept_without_asking_the_farmer_registry():
    lookup = Lookup()
    done = enricher.enrich_activity(activity(farmer_id="fr-0000000001", fayda_fan_id=FAN), lookup)
    assert farmer_of(done)["farmer_id"] == "FR-0000000001" and lookup.calls == []


@pytest.mark.parametrize("farmer", [
    {"fayda_fan_id": FAN},
    {"fayda_fan_id": "1234 5678 9012 3456"},
    {"fayda_id": FAN},
    {"farmer_id": "", "fayda_id": FAN},
    {"fayda_fan_id": FAN, "fayda_fin": FIN},
])
def test_a_fan_alone_gets_the_farmers_id_from_the_farmer_registry(farmer):
    lookup = Lookup()
    sent = activity(**farmer)
    before = copy.deepcopy(sent)
    done = enricher.enrich_activity(sent, lookup)
    assert lookup.calls == [FAN]
    assert farmer_of(done)["farmer_id"] == FARMER
    assert sent == before, "the stored message must not change"
    assert done["record"]["cs_sowing_details"] == sent["record"]["cs_sowing_details"]


@pytest.mark.parametrize(("data", "says"), [
    (activity(), "neither a Farmer ID nor a Fayda Alias Number (FAN)"),
    (activity(fayda_fan_id="12345"), "Fayda Alias Number (FAN): enter exactly 16 digits"),
    (activity(fayda_fin=FIN), "has only a FIN"),
    (activity(fayda_id=FIN), "has only a FIN"),
    (activity(farmer_id="FR-12"), "Farmer ID: enter FR- followed by exactly 10"),
    ({"record": {}}, "exactly one farmer"),
    ({"record": {"crop_farmer_lookup": [{"farmer_id": FARMER}, {"farmer_id": FARMER}]}}, "exactly one farmer"),
    ({"share_id": "sowing"}, "exactly one farmer"),
])
def test_an_activity_whose_farmer_cannot_be_completed_says_why(data, says):
    lookup = Lookup()
    with pytest.raises(enricher.IFarmEnrichmentError, match=says.replace("(", r"\(").replace(")", r"\)")):
        enricher.enrich_activity(data, lookup)
    assert lookup.calls == []


@pytest.mark.parametrize(("code", "says"), [
    ("FARMER_REFERENCE_NOT_FOUND", "No farmer with these IDs is in the Farmer Registry"),
    ("FARMER_REFERENCE_SOURCE_NOT_APPROVED", "not approved yet"),
    ("FARMER_REFERENCE_LOOKUP_UNAVAILABLE", "could not be reached"),
    ("FARMER_REFERENCE_RESPONSE_SIGNATURE_INVALID", "could not be verified"),
])
def test_a_farmer_registry_refusal_is_a_readable_sentence_that_names_no_id(monkeypatch, code, says):
    def refusing(self, farmer_id, fan=None):
        raise FarmerReferenceError(code)

    monkeypatch.setattr(G2PFarmerRegistryEnricherService, "search", refusing)
    with pytest.raises(enricher.IFarmEnrichmentError) as refused:
        enricher.enrich_activity(activity(fayda_fan_id=FAN))
    assert says in str(refused.value) and FAN not in str(refused.value)


def test_the_signed_lookup_is_asked_by_fan_only(monkeypatch):
    asked = []

    def answering(self, farmer_id, fan=None):
        asked.append((farmer_id, fan))
        return {"farmer_id": FARMER, "fan": FAN, "record_status": "ACTIVE"}

    monkeypatch.setattr(G2PFarmerRegistryEnricherService, "search", answering)
    assert farmer_of(enricher.IFarmEnricherService().enrich(activity(fayda_fan_id=FAN), Session()))["farmer_id"] == FARMER
    assert asked == [(None, FAN)]


def test_the_service_leaves_values_to_the_template():
    data = activity(farmer_id=FARMER)
    data["record"]["cs_sowing_details"][0]["commodity"] = "Tef"
    done = enricher.IFarmEnricherService().enrich(data, Session())
    assert done["record"]["cs_sowing_details"][0]["commodity"] == "Tef"
    assert done is not data


def test_a_later_version_of_an_activity_that_is_already_an_intake_is_refused():
    data = dict(activity(farmer_id=FARMER), record_id="r1", record_code="ACT-1", event_id="e2")
    with pytest.raises(enricher.IFarmEnrichmentError, match="ACT-1 is already an intake \\(event e1\\)"):
        enricher.IFarmEnricherService().enrich(data, Session(earlier="e1"))


def test_the_same_event_under_a_new_message_id_is_refused_once_it_is_an_intake():
    data = dict(activity(farmer_id=FARMER), record_id="r1", record_code="ACT-1", event_id="e1")
    with pytest.raises(enricher.IFarmEnrichmentError, match="ACT-1 is already an intake \\(event e1\\)"):
        enricher.IFarmEnricherService().enrich(data, Session(earlier="e1"))


def test_the_earlier_intake_is_looked_up_by_activity_whatever_the_event():
    from sqlalchemy.dialects import postgresql

    session = Session()
    assert enricher.earlier_intake(session, dict(activity(), record_id="r1", event_id="e2")) is None
    sql = str(session.queries[0].compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}))
    assert "'r1'" in sql and "'e2'" not in sql and "intake_form_submission_id IS NOT NULL" in sql
    assert enricher.earlier_intake(Session(earlier="e1"), activity()) is None  # no record_id: nothing to match


def test_an_activity_deleted_in_ifarm_makes_no_intake():
    lookup = Lookup()
    data = dict(activity(fayda_fan_id=FAN), record_id="r1", record_code="ACT-1", moment="deleted")
    with pytest.raises(enricher.IFarmEnrichmentError, match="ACT-1 was deleted in iFarm, so no intake is made"):
        enricher.IFarmEnricherService().enrich(data, Session())
    assert lookup.calls == []


def test_a_delete_after_the_activity_became_an_intake_says_it_was_deleted():
    data = dict(activity(farmer_id=FARMER), record_id="r1", record_code="ACT-1", moment="deleted")
    with pytest.raises(enricher.IFarmEnrichmentError) as refused:
        enricher.IFarmEnricherService().enrich(data, Session(earlier="e1"))
    assert "ACT-1 was deleted in iFarm after it became an intake (event e1)" in str(refused.value)
    assert "Apply" not in str(refused.value)


def test_the_fin_is_not_kept_in_the_enriched_copy():
    for farmer in ({"fayda_fan_id": FAN, "fayda_fin": FIN}, {"farmer_id": FARMER, "fayda_fin": FIN}):
        assert "fayda_fin" not in farmer_of(enricher.enrich_activity(activity(**farmer), Lookup()))


def test_the_platform_finds_the_enricher_and_every_ifarm_pattern_names_it():
    exported = importlib.import_module("openg2p_registry_cropsown_extension.ingestion_pipeline.enricher_services")
    assert exported.IFarmEnricherService is enricher.IFarmEnricherService
    patterns = [r for r in rows("incoming_model_semantic_patterns") if r["data_model_id"] == "ifarm_to_crop_intake"]
    assert len(patterns) == 4
    assert {r["raw_payload_enricher_class"] for r in patterns} == {"IFarmEnricherService"}


def test_the_template_builds_the_intake_from_the_enriched_activity():
    source = (ROOT / "templates/ifarm_to_crop_intake.j2").read_text(encoding="utf-8")
    done = enricher.enrich_activity(activity(fayda_id=FAN), Lookup())
    made = json.loads(Environment(undefined=ChainableUndefined).from_string(source).render(expanded=done))
    lookup = made["crop_farmer_lookup"][0]
    assert (lookup["farmer_id"], lookup["fayda_fan_id"]) == (FARMER, FAN) and "fayda_fin" not in lookup
    assert made["cs_sowing_details"] == [{"land_id": "P1", "area_sown": "1.4", "sync_id": "INGESTED"}]
