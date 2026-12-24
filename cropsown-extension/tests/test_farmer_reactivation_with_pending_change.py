"""A reactivation notice for a Farmer whose identity change is still waiting for approval.

The shipped template, the platform's change-request worker with Crop's wrapper around it, and the platform's
change-request service (which refuses a second pending change on a section) run against a real database.
Only the connection (SQLite), the approval engine and the notification are replaced.
"""
import asyncio
import importlib
import json
from datetime import datetime
from pathlib import Path

import pytest
from jinja2 import Environment
from seed_rows import rows
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.pool import StaticPool
from sqlalchemy.schema import CreateTable

pytest.importorskip("openg2p_registry_celery_worker")

import openg2p_registry_cropsown_extension as package  # noqa: E402
from openg2p_registry_cropsown_extension import pipeline_change_request  # noqa: E402

SOURCE = Path(package.__file__).resolve().parent
FARMER_REGISTER = "fa120001-0000-4000-8000-000000000001"
IDENTITY = "cropsown_farmer_identity_section_01"
STATUS = "cropsown_farmer_record_header"
FARMER_ID = "FR-0123456789"
STORED = {"first_name": "Abebe", "middle_name": "Kebede", "last_name": "Alemu"}


@compiles(UUID, "sqlite")
def _uuid_on_sqlite(element, compiler, **kw):
    return "CHAR(36)"


@compiles(JSONB, "sqlite")
def _jsonb_on_sqlite(element, compiler, **kw):
    return "JSON"


def seeded(model, row):
    """A seeded definition row as a model instance, its JSON columns parsed."""
    values = {}
    for column in model.__table__.columns:
        value = row.get(column.name)
        if value is None or value == "now()":
            continue
        is_json = column.type.__class__.__name__ in ("JSON", "JSONB")
        values[column.name] = json.loads(value) if is_json else value
    return model(**values)


@pytest.fixture()
def reactivate(monkeypatch):
    """Returns run(farmer_names, waiting_change, notice_names) -> what the notice left behind."""
    from openg2p_fastapi_common.context import component_registry

    models = importlib.import_module(package.__name__ + ".register_domain.models")
    for name, module in (("", package),
                         (".register_domain", importlib.import_module(package.__name__ + ".register_domain")),
                         (".register_domain.models", models),
                         (".register_domain.services",
                          importlib.import_module(package.__name__ + ".register_domain.services"))):
        monkeypatch.setitem(__import__("sys").modules, "openg2p_registry_extensions" + name, module)

    from openg2p_registry_core import models as core
    from openg2p_registry_core.helpers.notification import NotificationHelper
    from openg2p_registry_core.interfaces import G2PRegisterDomainFactory
    from openg2p_registry_core.services import G2PAweIntegrationService
    from openg2p_registry_core.services.g2p_attribute_value_validator import G2PAttributeValueValidator
    from openg2p_registry_core.services.g2p_change_request_worker_service import G2PChangeRequestWorkerService
    from openg2p_registry_core.services.g2p_register_change_request_service import G2PRegisterChangeRequestService

    worker = importlib.import_module("openg2p_registry_celery_worker.tasks.change_request_ingest_worker")

    async def no_workflow(*args, **kwargs):
        return None

    monkeypatch.setattr(G2PAweIntegrationService, "start_change_request_workflow", no_workflow)
    monkeypatch.setattr(NotificationHelper, "dispatch_change_request_notification", no_workflow)
    # Put back after the test: install() wraps the worker's function.
    monkeypatch.setattr(worker, "_process_change_request_ingest_async", worker._process_change_request_ingest_async)

    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(worker, "_session_maker", sessions)

    saved_components = list(component_registry)
    G2PRegisterDomainFactory()
    G2PAttributeValueValidator()
    G2PAweIntegrationService()
    G2PRegisterChangeRequestService()
    G2PChangeRequestWorkerService()
    assert pipeline_change_request.install()

    def run(farmer_names, waiting_change, notice_names):
        return asyncio.run(_run(farmer_names, waiting_change, notice_names))

    async def _run(farmer_names, waiting_change, notice_names):
        tables = (core.G2PRegisterDefinition, core.G2PRegisterSection, core.G2PRegisterUITab,
                  core.G2PRegisterUITabSection, core.G2PRegisterChangeRequest,
                  core.G2PRegisterChangeRequestPayload, core.IncomingClassifiedData,
                  core.IncomingEnrichedTransformedData, core.IncomingRawDataPayload, models.G2PRegisterFarmer)
        async with engine.begin() as connection:
            for model in tables:
                # The table only: other tests can leave the platform's PostgreSQL indexes on it, twice.
                await connection.execute(CreateTable(model.__table__))

        notice = {"event_id": "approval-1", "farmer_id": FARMER_ID,
                  "event_type": "farmer-registry.farmer-profile.v1",
                  "farmer_reference": {"farmer_id": FARMER_ID, "record_status": "ACTIVE", **notice_names}}
        environment = Environment()
        environment.filters["tojson"] = json.dumps
        template = (SOURCE / "templates/crop_farmer_search_response_intake.j2").read_text(encoding="utf-8")
        transformed = json.loads(environment.from_string(template).render(expanded=notice))

        async with sessions.begin() as session:
            for model, table in ((core.G2PRegisterDefinition, "g2p_register_definitions"),
                                 (core.G2PRegisterSection, "g2p_register_sections"),
                                 (core.G2PRegisterUITab, "g2p_register_ui_tabs"),
                                 (core.G2PRegisterUITabSection, "g2p_register_ui_tab_sections")):
                found = {}
                for row in rows(table):
                    if row["register_id"] != FARMER_REGISTER:
                        continue
                    if "section_id" in row and row["section_id"] not in (IDENTITY, STATUS):
                        continue
                    found[row[model.__table__.primary_key.columns.keys()[0]]] = row
                assert found, table
                session.add_all(seeded(model, row) for row in found.values())
            session.add(models.G2PRegisterFarmer(
                internal_record_id="farmer-1", functional_record_id=FARMER_ID, farmer_id=FARMER_ID,
                record_name="stored", search_text="stored", record_status="INACTIVE",
                record_status_reason="Moved", created_by="officer", created_at=datetime.now(),
                last_approved_at=datetime.now(), last_approved_by="officer", **farmer_names))
            session.add(core.G2PRegisterChangeRequest(
                change_request_id="waiting", record_name="stored", register_id=FARMER_REGISTER, tab_id="tab",
                internal_record_id="farmer-1", section_id=IDENTITY, section_register_id=FARMER_REGISTER,
                source_partner_id="system", change_request_source="STAFF_PORTAL", created_by="officer",
                created_at=datetime.now(),
                no_of_verifications_required=0, no_of_verifications_done=0, approval_status="PENDING"))
            session.add(core.G2PRegisterChangeRequestPayload(
                change_request_id="waiting", change_payload=[waiting_change], search_text="stored"))
            session.add(core.IncomingClassifiedData(
                ingest_id="ingest-1", data_model_id="profile", semantic_pattern_id="profile", partner_id="crop", register_id=FARMER_REGISTER, section_id=IDENTITY,
                internal_record_id="farmer-1", pipeline_action="UPDATE", classified_date_time=datetime.now(), ingestion_status="PROCESSING",
                ingestion_number_of_attempts=0))
            session.add(core.IncomingEnrichedTransformedData(ingest_id="ingest-1", transformed_data_json=transformed))
            session.add(core.IncomingRawDataPayload(
                ingest_id="ingest-1", raw_data_json={"body": {"message": {"payload": notice}}}))

        try:
            await worker._process_change_request_ingest_async("ingest-1")
        except Exception as error:  # noqa: BLE001 - the worker records the failure and raises it again
            raised = str(error)
        else:
            raised = None

        async with sessions() as session:
            classified = await session.get(core.IncomingClassifiedData, "ingest-1")
            new = (await session.execute(
                select(core.G2PRegisterChangeRequest.section_id,
                       core.G2PRegisterChangeRequestPayload.change_payload)
                .join(core.G2PRegisterChangeRequestPayload,
                      core.G2PRegisterChangeRequestPayload.change_request_id
                      == core.G2PRegisterChangeRequest.change_request_id)
                .where(core.G2PRegisterChangeRequest.change_request_id != "waiting"))).all()
            return raised, classified.ingestion_status, new

    yield run
    component_registry[:] = saved_components
    asyncio.run(engine.dispose())


def test_a_reactivation_that_changes_only_the_status_goes_through(reactivate):
    names = {**STORED, "farmer_name": "Abebe Kebede Alemu"}
    raised, ingestion_status, new = reactivate(names, {"mobile_number": "912345678"}, STORED)
    assert raised is None
    assert ingestion_status == "PROCESSED"
    ((section_id, payload),) = new
    assert section_id == STATUS
    assert payload[0]["record_status"] == "ACTIVE"


def test_a_reactivation_carrying_the_name_that_is_waiting_for_approval_is_refused(reactivate):
    """A known limit of the platform: one pending change per record and section, and the notice is one unit."""
    renamed = {**STORED, "last_name": "Tadesse"}
    names = {**STORED, "farmer_name": "Abebe Kebede Alemu"}
    raised, ingestion_status, new = reactivate(names, {"last_name": "Tadesse"}, renamed)
    assert "pending change request already exists" in raised
    assert ingestion_status == "PENDING"  # tried again, then FAILED
    assert new == []


def test_a_reactivation_of_a_farmer_with_an_outdated_full_name_is_refused_while_a_change_waits(reactivate):
    """A known limit: the notice carries the full name, so an outdated one makes it an identity change too."""
    names = {**STORED, "farmer_name": "Abebe Kebede Tadesse"}
    raised, ingestion_status, new = reactivate(names, {"mobile_number": "912345678"}, STORED)
    assert "pending change request already exists" in raised
    assert ingestion_status == "PENDING"
    assert new == []
