"""The approval facts (change_type, source) are set on the server for every change request, never from a payload."""
import asyncio
import importlib
import sys
import types
from types import SimpleNamespace

import pytest

PACKAGE = "openg2p_registry_cropsown_extension"


def _module(name, **attrs):
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    return module


@pytest.fixture
def installed(monkeypatch):
    started = []
    registry = []

    class Component:
        def __init__(self):
            registry.append(self)

        @classmethod
        def get_component(cls):
            return next((item for item in registry if isinstance(item, cls)), None)

    class Aware(Component):
        async def start_change_request_workflow(self, session, change_request, domain_fields, **kwargs):
            started.append(domain_fields)

    class Payload(Component):
        pass

    class Worker(Component):
        async def create_change_request(self, payload, session, source_partner_id=None, created_by=None,
                                        change_request_source=None):
            return SimpleNamespace(source_partner_id=source_partner_id, internal_record_id="rec-1")
    Aware()
    Worker()
    stubs = {
        "openg2p_fastapi_common": _module("openg2p_fastapi_common"),
        "openg2p_fastapi_common.context": _module("openg2p_fastapi_common.context", component_registry=registry),
        "openg2p_registry_core": _module("openg2p_registry_core"),
        "openg2p_registry_core.services": _module("openg2p_registry_core.services",
            G2PAweIntegrationService=Aware, G2PChangeRequestSectionPayloadService=Payload),
        "openg2p_registry_core.services.change_request_payload_utils": _module(
            "openg2p_registry_core.services.change_request_payload_utils",
            domain_fields_from_change_payload=lambda item: dict(item)),
        "openg2p_registry_core.services.g2p_change_request_worker_service": _module(
            "openg2p_registry_core.services.g2p_change_request_worker_service", G2PChangeRequestWorkerService=Worker),
    }
    # The module imports the enricher, which subclasses a platform interface: load it with the real package first.
    importlib.import_module(PACKAGE + ".ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services")
    for key, value in stubs.items():
        monkeypatch.setitem(sys.modules, key, value)
    module = importlib.import_module(PACKAGE + ".pipeline_change_request")
    assert module.install() is True
    return SimpleNamespace(aware=Aware.get_component(), worker=Worker.get_component(), started=started,
                           registry=registry, Aware=Aware, Worker=Worker)


def test_a_request_signed_by_the_farmer_registry_carries_its_source(installed):
    payload = SimpleNamespace(change_payload=[{"first_name": "A"}])
    asyncio.run(installed.worker.create_change_request(payload, None, "PARTNER_FARMER_REGISTRY", "system"))
    assert installed.started == [[{"first_name": "A", "change_type": "UPDATE", "source": "farmer-registry"}]]


def test_the_api_process_registers_the_facts_service_once_without_the_worker_install(installed):
    module = importlib.import_module(PACKAGE + ".pipeline_change_request")
    assert module.protect_approval_facts() is True and module.protect_approval_facts() is True
    assert [type(item).__name__ for item in installed.registry].count("ApprovalFactsAweIntegrationService") == 1
    assert type(installed.Aware.get_component()).__name__ == "ApprovalFactsAweIntegrationService"
    assert type(installed.Worker.get_component()).__name__ == "PipelineChangeRequestWorkerService"
    assert module.install() is True
    assert [type(item).__name__ for item in installed.registry].count("PipelineChangeRequestWorkerService") == 1


def test_a_payload_cannot_claim_the_farmer_registry_as_its_source(installed):
    change_request = SimpleNamespace(source_partner_id=None, internal_record_id="rec-1")
    asyncio.run(installed.aware.start_change_request_workflow(
        None, change_request, [{"first_name": "A", "source": "farmer-registry", "change_type": "ADD"}]))
    assert installed.started == [[{"first_name": "A", "change_type": "UPDATE", "source": "unverified"}]]


def test_another_partner_is_unverified(installed):
    payload = SimpleNamespace(change_payload=[{}])
    asyncio.run(installed.worker.create_change_request(payload, None, "PARTNER_CROP_SOWN_PARTNER_INTERNAL", "system"))
    assert installed.started[0][0]["source"] == "unverified"


def test_a_change_never_carries_the_record_identifier():
    module = importlib.import_module(PACKAGE + ".pipeline_change_request")
    row = {"functional_record_id": "FR-1", "first_name": "A"}
    module.drop_record_identifier(row)
    assert row == {"first_name": "A"}

    class Row:
        __pydantic_extra__ = {"functional_record_id": "FR-1", "first_name": "A"}
        model_fields_set = {"functional_record_id", "first_name"}
    model = Row()
    module.drop_record_identifier(model)
    assert model.__pydantic_extra__ == {"first_name": "A"} and model.model_fields_set == {"first_name"}
