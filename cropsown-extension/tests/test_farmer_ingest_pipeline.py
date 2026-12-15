"""Farmer notices through the platform's own ingest pipeline, stored in a real database.

Only what lives outside the pipeline is replaced: the Partner Management lookup and the connection
(SQLite instead of PostgreSQL, with the two advisory-lock functions the extension calls answered as no-ops).
"""

import asyncio
import copy
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import event, select, update
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.pool import StaticPool

from openg2p_registry_core.helpers import PatternMatcher
from openg2p_registry_core.models import (
    DataModel,
    IncomingModelKeyPath,
    IncomingRawData,
    IncomingRawDataPayload,
)
from openg2p_registry_core.services import g2p_ingest_service
from openg2p_registry_cropsown_extension.farmer_reference.ingest import (
    PROFILE,
    G2PIngestService,
    G2PRegistryException,
    install,
)

SOURCE = Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_cropsown_extension"
KEY_PATHS = SOURCE / "meta_data" / "registry-inbound-message-rules" / "incoming_model_key_paths.sql"
PROFILE_MODEL_ID = "ff2f9803-5f2a-51e2-ab70-225cb58c01e6"


@compiles(UUID, "sqlite")
def _uuid_on_sqlite(element, compiler, **kw):
    return "CHAR(36)"


@compiles(JSONB, "sqlite")
def _jsonb_on_sqlite(element, compiler, **kw):
    return "JSON"


def seeded_profile_key_path():
    """The Farmer profile row of the shipped seed, so the test follows the metadata."""
    row, = [line for line in KEY_PATHS.read_text(encoding="utf-8").splitlines() if PROFILE_MODEL_ID in line]
    key_path_id, data_model_id, message_id, sender, signature, payload, list_elements = (
        value.replace("''", "'") for value in re.findall(r"'((?:[^']|'')*)'", row)
    )
    return IncomingModelKeyPath(
        key_path_id=key_path_id, data_model_id=data_model_id, key_path_for_message_id=message_id,
        key_path_for_sender=sender, key_path_for_signature=signature,
        key_path_for_signature_payload=payload, is_list=False, key_path_for_list_elements=list_elements,
    )


def notice(event_id="approval-1", farmer_id="FR-0000000123", envelope_id="delivery-1"):
    return {
        "body": {
            "header": {"message_id": envelope_id, "sender_id": "farmer-registry", "signature": "signed"},
            "message": {"payload": {
                "event_id": event_id,
                "farmer_id": farmer_id,
                "farmer_reference": {"farmer_id": farmer_id},
            }},
        },
    }


@pytest.fixture()
def pipeline(monkeypatch):
    from openg2p_fastapi_common.context import component_registry

    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)

    @event.listens_for(engine.sync_engine, "connect")
    def answer_advisory_lock(connection, _):
        connection.create_function("hashtextextended", 2, lambda key, seed: 0)
        connection.create_function("pg_advisory_xact_lock", 1, lambda key: None)

    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def prepare():
        async with engine.begin() as connection:
            for model in (DataModel, IncomingModelKeyPath, IncomingRawData, IncomingRawDataPayload):
                await connection.run_sync(model.__table__.create)
        async with sessions.begin() as session:
            session.add(DataModel(data_model_id=PROFILE_MODEL_ID, data_model_mnemonic=PROFILE,
                                  pattern_for_data_model="unused", is_active=True))
            session.add(seeded_profile_key_path())

    asyncio.run(prepare())

    async def registered_sender(self, mnemonic):
        return SimpleNamespace(partner_id=f"partner-{mnemonic}")

    saved_components = list(component_registry)
    monkeypatch.setattr(g2p_ingest_service, "get_async_session_maker", lambda: sessions)
    monkeypatch.setattr(G2PIngestService, "_get_partner_from_partner_mnemonic", registered_sender)
    PatternMatcher()
    install()
    yield SimpleNamespace(
        ingest=lambda raw: asyncio.run(G2PIngestService.get_component().ingest_data(PROFILE, copy.deepcopy(raw))),
        run=lambda statement: asyncio.run(_scalars(sessions, statement)),
        key_path_for_message_id=lambda path: asyncio.run(_execute(
            sessions, update(IncomingModelKeyPath).values(key_path_for_message_id=path))),
    )
    component_registry[:] = saved_components
    asyncio.run(engine.dispose())


async def _scalars(sessions, statement):
    async with sessions.begin() as session:
        return (await session.execute(statement)).scalars().all()


async def _execute(sessions, statement):
    async with sessions.begin() as session:
        await session.execute(statement)


def stored_rows(pipeline):
    return pipeline.run(select(IncomingRawData.ingest_message_id))


def test_the_same_notice_twice_is_stored_once_and_gets_the_same_receipt(pipeline):
    first = pipeline.ingest(notice("approval-1", envelope_id="delivery-1"))
    again = pipeline.ingest(notice("approval-1", envelope_id="delivery-2"))
    assert again == first
    assert stored_rows(pipeline) == ["approval-1"]
    assert len(pipeline.run(select(IncomingRawDataPayload.ingest_id))) == 1


def test_a_notice_with_a_new_event_id_still_goes_through(pipeline):
    first = pipeline.ingest(notice("approval-1"))
    second = pipeline.ingest(notice("approval-2"))
    assert second != first
    assert sorted(stored_rows(pipeline)) == ["approval-1", "approval-2"]
    assert pipeline.ingest(notice("approval-2")) == second
    assert len(stored_rows(pipeline)) == 2


def test_a_notice_stored_under_its_envelope_id_before_the_change_is_still_recognised(pipeline):
    pipeline.key_path_for_message_id("$.body.header.message_id")
    first = pipeline.ingest(notice("approval-1", envelope_id="delivery-1"))
    pipeline.key_path_for_message_id("$.body.message.payload.event_id")
    assert pipeline.ingest(notice("approval-1", envelope_id="delivery-2")) == first
    assert stored_rows(pipeline) == ["delivery-1"]


def test_a_notice_without_an_event_id_is_refused_and_not_stored(pipeline):
    raw = notice()
    del raw["body"]["message"]["payload"]["event_id"]
    with pytest.raises(G2PRegistryException, match="must have an event ID and matching Farmer IDs"):
        pipeline.ingest(raw)
    assert stored_rows(pipeline) == []


def test_a_notice_with_two_different_farmer_ids_is_refused_and_not_stored(pipeline):
    raw = notice(farmer_id="FR-0000000123")
    raw["body"]["message"]["payload"]["farmer_reference"]["farmer_id"] = "FR-0000000456"
    with pytest.raises(G2PRegistryException, match="must have an event ID and matching Farmer IDs"):
        pipeline.ingest(raw)
    assert stored_rows(pipeline) == []
