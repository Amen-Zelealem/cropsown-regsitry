"""A farmer closed in the Farmer registry is closed here too, through an approved change request.

The Farmer registry's change notice names the farmer only. Its current version is
read through the signed lookup, which asks for an ACTIVE farmer, so a deactivated
farmer used to come back as not found and the notice failed: the farmer stayed
Active here. Now the same person (pinned by its immutable source record id) is
asked for as INACTIVE, and that signed answer queues one managed STATUS change
request on the Farmer record's status section. Nothing changes before it is
approved; then the Farmer carries the source's status.
"""

import asyncio
import importlib
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)
from sqlalchemy import String, select
from sqlalchemy.orm import Mapped, mapped_column

lookup = importlib.import_module("openg2p_registry_cropsown_extension.farmer_reference.lookup")
profile = importlib.import_module("openg2p_registry_cropsown_extension.farmer_reference.profile")
ledger = importlib.import_module("openg2p_registry_cropsown_extension.farmer_reference.models")
onboarding = importlib.import_module("openg2p_registry_cropsown_extension.farmer_reference.onboarding")
Error = profile.FarmerReferenceError

FAN = "0012345678901234"
FARMER = "FR-000000000001"
SOURCE_PERSON = "synthetic-person"
NOW = datetime.now(UTC)


@pytest.fixture(scope="module")
def client():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
    public = key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode()
    cfg = lookup.LookupConfig(
        url="https://synthetic-source.invalid/search", sender_id="synthetic-receiver",
        source_id="synthetic-source", signing_key=private, signing_kid="synthetic-caller",
        source_public_key=public, source_kid="synthetic-source-key",
        consent_audience="synthetic-consent", consent_controller="synthetic-controller",
        consent_purpose="synthetic-purpose", consent_scopes=("farmer_identity",))
    return lookup.FarmerLookup(cfg, lookup.RecordContract())


def signed(client, request, **changes):
    record = {"internal_record_id": SOURCE_PERSON, "functional_record_id": FARMER,
              "foundational_id": FAN, "record_status": "ACTIVE",
              "last_approved_at": (NOW - timedelta(seconds=10)).isoformat()}
    record.update(changes)
    body = {
        "header": {"version": "1.0.0", "message_ts": NOW.isoformat(), "status": "succ",
                   "sender_id": client.config.source_id, "receiver_id": client.config.sender_id,
                   "action": "search", "message_id": request["header"]["message_id"],
                   "meta": {"signature_validation": "enabled", "consent_enforcement": "enabled"}},
        "message": {"transaction_id": request["message"]["transaction_id"], "search_response": [{
            "status": "succ", "reference_id": request["message"]["search_request"][0]["reference_id"],
            "data": {"reg_records": [record]}}]},
    }
    body["signature"] = lookup.detached_sign(lookup.canonical(body), client.config.signing_key,
                                             client.config.source_algorithm, client.config.source_kid)
    return body


def query_of(request):
    return request["message"]["search_request"][0]["search_criteria"]["query"]["value"]["expression"]["query"]


def test_a_normal_lookup_still_asks_for_an_active_farmer(client):
    request = client.build_request(FARMER, FAN, now=NOW, source_record_id=SOURCE_PERSON)
    assert query_of(request)["record_status"] == {"$eq": "ACTIVE"}


def test_a_closed_farmer_is_asked_for_by_its_pinned_source_person(client):
    request = client.build_request(FARMER, FAN, now=NOW, source_record_id=SOURCE_PERSON, record_status="INACTIVE")
    assert query_of(request) == {"functional_record_id": {"$eq": FARMER},
                                 "record_status": {"$eq": "INACTIVE"},
                                 "internal_record_id": {"$eq": SOURCE_PERSON}}
    result = client.verify_response(signed(client, request, record_status="INACTIVE"), request, FARMER, FAN,
                                    now=NOW, expected_source_record_id=SOURCE_PERSON, expected_status="INACTIVE")
    assert result.record_status == "INACTIVE"
    assert result.source_record_id == SOURCE_PERSON


def test_an_active_answer_is_active(client):
    request = client.build_request(FARMER, FAN, now=NOW, source_record_id=SOURCE_PERSON)
    result = client.verify_response(signed(client, request), request, FARMER, FAN, now=NOW,
                                    expected_source_record_id=SOURCE_PERSON)
    assert result.record_status == "ACTIVE"


def test_an_inactive_record_never_passes_as_active(client):
    request = client.build_request(FARMER, FAN, now=NOW)
    with pytest.raises(Error, match="SOURCE_NOT_APPROVED"):
        client.verify_response(signed(client, request, record_status="INACTIVE"), request, FARMER, FAN, now=NOW)


def test_a_closed_farmer_is_read_only_for_a_referenced_person(client):
    request = client.build_request(FARMER, FAN, now=NOW, record_status="INACTIVE")
    with pytest.raises(Error, match="INVALID_SOURCE_STATUS"):
        client.verify_response(signed(client, request, record_status="INACTIVE"), request, FARMER, FAN,
                               now=NOW, expected_status="INACTIVE")


def test_no_other_status_can_be_asked_for(client):
    with pytest.raises(Error, match="INVALID_SOURCE_STATUS"):
        client.build_request(FARMER, FAN, now=NOW, source_record_id=SOURCE_PERSON, record_status="ARCHIVED")


# The managed STATUS request, on SQLite (the advisory lock is PostgreSQL only).

pytest.importorskip("aiosqlite")
from openg2p_fastapi_common.models import BaseORMModel  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402


class Farmer(BaseORMModel):
    __tablename__ = "test_status_farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_id: Mapped[str] = mapped_column(String)
    fayda_fan_id: Mapped[str | None] = mapped_column(String, nullable=True)
    fayda_fin: Mapped[str | None] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String, default="ACTIVE")
    last_approved_at: Mapped[str] = mapped_column(String, default="2026-10-24")
    last_approved_by: Mapped[str] = mapped_column(String, default="reviewer")


class NativeCr(BaseORMModel):
    __tablename__ = "test_status_native_cr"
    change_request_id: Mapped[str] = mapped_column(String, primary_key=True)
    local_farmer_id: Mapped[str] = mapped_column(String)
    change: Mapped[str] = mapped_column(String)


TABLES = [model.__table__ for model in (*ledger.REFERENCE_MODELS, Farmer, NativeCr)]


def snapshot(status, version):
    return lookup.VerifiedFarmer("synthetic-source", SOURCE_PERSON, version,
                                 {"farmer_id": FARMER, "fayda_fan_id": FAN}, datetime.now(UTC),
                                 "synthetic-digest", None, status)


async def scenario(steps):
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as connection:
        await connection.run_sync(lambda conn: BaseORMModel.metadata.create_all(conn, tables=TABLES))
    sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    async def create_status(session, local_id, change, **kwargs):
        row = NativeCr(change_request_id=str(uuid4()), local_farmer_id=local_id, change=repr(sorted(change.items())))
        session.add(row)
        await session.flush()
        return row

    async def no_profile_cr(*args, **kwargs):
        raise AssertionError("a status change creates no profile change request")

    service = onboarding.OnboardingService(Farmer, no_profile_cr, None, create_status)
    async with sessions.begin() as session:
        session.add(Farmer(internal_record_id="local-1", farmer_id=FARMER, fayda_fan_id=FAN))
        session.add(ledger.FarmerReference(reference_id="ref-1", source_system="synthetic-source",
                                           source_record_id=SOURCE_PERSON, farmer_id=FARMER, uid=FAN,
                                           local_farmer_id="local-1", applied_version=100, state="APPROVED"))
    try:
        return await steps(service, sessions)
    finally:
        await engine.dispose()


def test_a_closed_farmer_queues_one_status_request_and_changes_nothing_yet():
    async def steps(service, sessions):
        async with sessions.begin() as session:
            first = await service.queue_status_change(session, snapshot("INACTIVE", 200))
            again = await service.queue_status_change(session, snapshot("INACTIVE", 200))
            farmer = await session.get(Farmer, "local-1")
            outbox = (await session.execute(select(ledger.FarmerWorkflowOutbox))).scalars().all()
            return first, again, farmer.record_status, outbox
    first, again, status, outbox = asyncio.run(scenario(steps))
    assert first.action == "STATUS" and first.state == "PENDING"
    assert first.profile == {"record_status": "INACTIVE", "record_status_reason": "Deactivated in the Farmer Registry"}
    assert again.request_id == first.request_id
    assert status == "ACTIVE"
    assert [entry.request_id for entry in outbox] == [first.request_id]


def test_the_approved_status_request_records_the_version():
    async def steps(service, sessions):
        async with sessions.begin() as session:
            request = await service.queue_status_change(session, snapshot("INACTIVE", 200))
            # The native approval writes the status; then the decision is recorded.
            (await session.get(Farmer, "local-1")).record_status = "INACTIVE"
            await service.record_decision(session, request.native_cr_id, True)
            reference = await session.get(ledger.FarmerReference, "ref-1")
            return request.state, reference.applied_version, reference.state
    assert asyncio.run(scenario(steps)) == ("APPROVED", 200, "APPROVED")


def test_an_approval_that_did_not_write_the_status_is_refused():
    async def steps(service, sessions):
        async with sessions.begin() as session:
            request = await service.queue_status_change(session, snapshot("INACTIVE", 200))
            with pytest.raises(Error, match="APPROVED_LOCAL_REQUIRED"):
                await service.record_decision(session, request.native_cr_id, True)
    asyncio.run(scenario(steps))


def test_nothing_is_queued_when_the_farmer_already_has_the_status_or_the_version_is_old():
    async def steps(service, sessions):
        async with sessions.begin() as session:
            same = await service.queue_status_change(session, snapshot("ACTIVE", 200))
            old = await service.queue_status_change(session, snapshot("INACTIVE", 100))
            return same, old
    assert asyncio.run(scenario(steps)) == (None, None)


def test_a_reopened_farmer_queues_the_active_status():
    async def steps(service, sessions):
        async with sessions.begin() as session:
            (await session.get(Farmer, "local-1")).record_status = "INACTIVE"
            request = await service.queue_status_change(session, snapshot("ACTIVE", 300))
            return request.profile
    assert asyncio.run(scenario(steps)) == {"record_status": "ACTIVE",
                                            "record_status_reason": "Reactivated in the Farmer Registry"}


def test_a_rejected_status_request_leaves_the_reference_approved():
    async def steps(service, sessions):
        async with sessions.begin() as session:
            request = await service.queue_status_change(session, snapshot("INACTIVE", 200))
            await service.record_decision(session, request.native_cr_id, False)
            reference = await session.get(ledger.FarmerReference, "ref-1")
            return request.state, reference.state, reference.applied_version
    assert asyncio.run(scenario(steps)) == ("REJECTED", "APPROVED", 100)


# The native side: the approval applies exactly the queued status; the notice
# turns "not found as active" into the status request.

native = importlib.import_module("openg2p_registry_cropsown_extension.farmer_reference.native")
from types import SimpleNamespace  # noqa: E402
from unittest.mock import AsyncMock, patch  # noqa: E402

STATUS = {"record_status": "INACTIVE", "record_status_reason": "Deactivated in the Farmer Registry"}
REFERENCE = SimpleNamespace(local_farmer_id="local-1", farmer_id=FARMER, uid=FAN, state="APPROVED",
                            source_system="synthetic-source", source_record_id=SOURCE_PERSON)


def approve(payload_row, section_id="cropsown_farmer_record_header"):
    service = object.__new__(native.ReferenceChangeRequestService)
    request = SimpleNamespace(action="STATUS", profile=dict(STATUS))
    change_request = SimpleNamespace(change_request_id="cr-1", internal_record_id="local-1")
    section = SimpleNamespace(section_id=section_id, section_register_id="farmer-register")
    payload = SimpleNamespace(change_payload=[payload_row])
    platform_apply = AsyncMock()
    marked = AsyncMock()
    with patch.object(native.ReferenceChangeRequestService, "validate_register_definition",
                      new=AsyncMock(return_value=SimpleNamespace(register_mnemonic="Farmer"))), \
            patch.object(native, "guard_farmer_approval", new=AsyncMock(return_value=(REFERENCE, request))), \
            patch.object(native.ReferenceChangeRequestService, "_get_change_request_payload",
                         new=AsyncMock(return_value=payload)), \
            patch.object(native.G2PRegisterChangeRequestService, "approve_register", new=platform_apply), \
            patch.object(native, "mark_dependent_records_status", new=marked):
        asyncio.run(service.approve_register(change_request, section, session=object()))
    return platform_apply, marked


def test_the_approved_status_request_is_applied_and_marked_on_the_records():
    platform_apply, marked = approve({**STATUS, "internal_record_id": "local-1", "edit_action": "UPDATE"})
    platform_apply.assert_awaited_once()
    marked.assert_awaited_once()
    assert marked.await_args.args[1:] == ("local-1", "INACTIVE")


@pytest.mark.parametrize("row, section_id", [
    ({**STATUS, "record_status": "ACTIVE", "internal_record_id": "local-1", "edit_action": "UPDATE"},
     "cropsown_farmer_record_header"),
    ({**STATUS, "first_name": "Changed", "internal_record_id": "local-1", "edit_action": "UPDATE"},
     "cropsown_farmer_record_header"),
    ({**STATUS, "internal_record_id": "another-farmer", "edit_action": "UPDATE"}, "cropsown_farmer_record_header"),
    ({**STATUS, "internal_record_id": "local-1", "edit_action": "UPDATE"}, "cropsown_farmer_identity_section_01"),
])
def test_a_status_request_changed_after_queueing_is_refused(row, section_id):
    with pytest.raises(Error, match="MANAGED_PAYLOAD_CHANGED"):
        approve(row, section_id)


def notice(lookup_current, local_status="ACTIVE"):
    service = object.__new__(native.ReferenceIngestionService)
    payload = SimpleNamespace(section_register_id="farmer-register", internal_record_id="local-1",
                              register_id="farmer-register", section_id="cropsown_farmer_identity_section_01")
    session = SimpleNamespace(get=AsyncMock())
    definition = SimpleNamespace(register_mnemonic="Farmer", register_id="farmer-register")
    farmer = SimpleNamespace(record_status=local_status)

    async def get(model, key):
        if model is native.G2PRegisterDefinition:
            return definition
        if model is native.G2PRegisterChangeRequest:
            return "status-cr"
        return farmer
    session.get.side_effect = get
    result = SimpleNamespace(scalar_one_or_none=lambda: REFERENCE)
    session.execute = AsyncMock(return_value=result)
    client = SimpleNamespace(config=SimpleNamespace(source_id="synthetic-source"), lookup_current=lookup_current)
    queued = AsyncMock(return_value=SimpleNamespace(native_cr_id="status-cr"))
    updates = AsyncMock(side_effect=AssertionError("no profile update"))
    with patch.object(native, "configured_lookup", return_value=client), \
            patch.object(native.ReferenceIngestionService, "_require_identity_section", new=AsyncMock()), \
            patch("openg2p_registry_cropsown_extension.farmer_reference.notification.notification_change_identity",
                  return_value=(FARMER, FAN)), \
            patch.object(native, "domain_models",
                         return_value=SimpleNamespace(G2PRegisterFarmer=type("Farmer", (), {}))), \
            patch.object(native, "onboarding_service",
                         return_value=SimpleNamespace(queue_status_change=queued, queue_current_update=updates)):
        with patch.object(native, "setting", return_value="partner"):
            answer = asyncio.run(service.create_change_request(payload, session, "partner", "system",
                                                               native.INGESTION_PIPELINE_SOURCE))
    return answer, queued


def test_a_notice_for_a_deactivated_farmer_queues_the_status_request():
    closed = snapshot("INACTIVE", 200)
    calls = []

    async def lookup_current(farmer_id, uid, source_record_id, *, record_status="ACTIVE"):
        calls.append(record_status)
        if record_status == "ACTIVE":
            raise Error("FARMER_REFERENCE_NOT_FOUND")
        return closed
    answer, queued = notice(lookup_current)
    assert calls == ["ACTIVE", "INACTIVE"]
    assert answer == "status-cr"
    assert queued.await_args.args[1] is closed


def test_a_farmer_not_found_either_way_keeps_the_original_refusal():
    async def lookup_current(farmer_id, uid, source_record_id, *, record_status="ACTIVE"):
        raise Error("FARMER_REFERENCE_NOT_FOUND" if record_status == "ACTIVE" else "FARMER_REFERENCE_RESPONSE_REJECTED")
    with pytest.raises(Error, match="FARMER_REFERENCE_NOT_FOUND"):
        notice(lookup_current)


def test_a_notice_for_a_reopened_farmer_queues_the_active_status_first():
    current = snapshot("ACTIVE", 300)

    async def lookup_current(farmer_id, uid, source_record_id, *, record_status="ACTIVE"):
        return current
    answer, queued = notice(lookup_current, local_status="INACTIVE")
    assert answer == "status-cr"
    assert queued.await_args.args[1] is current
