"""A Farmer's status follows the Farmer Registry's profile notice (record status section)."""
import asyncio
import sys
import types
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from sqlalchemy import String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from openg2p_registry_cropsown_extension.farmer_reference import request, status

FARMER = "FR-0123456789"
SEEDS = Path(__file__).parents[1] / "src" / "openg2p_registry_cropsown_extension" / "meta_data"


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    __tablename__ = "farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    functional_record_id: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)
    fayda_fan_id: Mapped[str] = mapped_column(String, nullable=True)
    fayda_fin: Mapped[str] = mapped_column(String, nullable=True)


class CropSown(Base):
    __tablename__ = "crop_sown"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    link_internal_record_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)
    record_status_reason: Mapped[str] = mapped_column(String, nullable=True)


def notice(record_status, farmer_id=FARMER):
    return {"event_type": "farmer-registry.farmer-profile.v1", "farmer_id": farmer_id,
            "farmer_reference": {"farmer_id": farmer_id, "record_status": record_status}}


def _fake_module(name, **attrs):
    mod = types.ModuleType(name)
    mod.__dict__.update(attrs)
    return mod


class StatusFromNoticeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        self.original_model = status._farmer_model
        status._farmer_model = lambda: Farmer
        self.requests = []

    async def asyncTearDown(self):
        status._farmer_model = self.original_model
        await self.engine.dispose()

    async def follow(self, farmers, message):
        async def create(session, internal_record_id, new_status):
            self.requests.append((internal_record_id, new_status))
        async with self.sessions.begin() as session:
            session.add_all([Farmer(internal_record_id=i, functional_record_id=f, record_status=s)
                             for i, f, s in farmers])
        async with self.sessions() as session:
            return await status.follow_notice_status(session, message, create)

    async def test_deactivation_is_applied(self):
        self.assertTrue(await self.follow([("a", FARMER, "ACTIVE")], notice("INACTIVE")))
        self.assertEqual(self.requests, [("a", "INACTIVE")])

    async def test_reactivation_is_applied(self):
        self.assertTrue(await self.follow([("a", FARMER, "INACTIVE")], notice("ACTIVE")))
        self.assertEqual(self.requests, [("a", "ACTIVE")])

    async def test_same_status_is_ignored(self):
        self.assertFalse(await self.follow([("a", FARMER, "INACTIVE")], notice("INACTIVE")))
        self.assertEqual(self.requests, [])

    async def test_other_values_are_ignored(self):
        for value in ("ARCHIVED", "", None, 5, "active"):
            self.assertFalse(await self.follow([], notice(value)))
        self.assertEqual(self.requests, [])

    async def test_unknown_or_archived_farmer_is_ignored(self):
        self.assertFalse(await self.follow([("b", FARMER, "ARCHIVED")], notice("INACTIVE")))
        self.assertFalse(await self.follow([], notice("INACTIVE", "FR-9999999999")))
        self.assertEqual(self.requests, [])

    async def test_notice_without_a_profile_is_ignored(self):
        self.assertFalse(await self.follow([], {"farmer_id": FARMER}))
        self.assertEqual(self.requests, [])


class StatusPolicyTests(unittest.TestCase):
    def test_status_section_uses_the_same_approval_policy_as_the_identity_section(self):
        text = (SEEDS / "awe-integration" / "g2p_registry_awe_policy_configurations.sql").read_text()
        rows = [line for line in text.splitlines() if "verified-update-skips-review" in line]
        sections = {"cropsown_farmer_identity_section_01", "cropsown_farmer_record_header"}
        self.assertEqual({s for s in sections for line in rows if s in line}, sections)

    def test_registration_date_widget_does_not_default_to_today(self):
        text = (SEEDS / "register-metadata" / "g2p_register_sections.sql").read_text()
        start = text.index("'cropsown_farmer_identity_section_01'")
        end = text.index("'cropsown_farmer_location_section_02'", start)
        identity_section = text[start:end]
        reg_date = identity_section[identity_section.index('"widget-id": "registration_date"'):]
        reg_date = reg_date[:reg_date.index("}")]
        self.assertNotIn('"widget-data-default"', reg_date)


class WorkerProfileStatusHookTests(unittest.IsolatedAsyncioTestCase):
    """Profile notices processed by the Celery worker create the companion status change request."""

    async def _run_hook(self, classified, raw_payload):
        from openg2p_registry_cropsown_extension import pipeline_change_request

        class Session:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def get(self, model, key):
                return classified if model is Classified else raw_payload

            async def commit(self):
                self.committed = True

        class Classified:
            pass

        class RawPayload:
            pass

        class Action:
            UPDATE = SimpleNamespace(value="UPDATE")

        session = Session()
        session.committed = False
        core_models = _fake_module(
            "openg2p_registry_core.models",
            IncomingClassifiedData=Classified,
            IncomingRawDataPayload=RawPayload,
            PipelineActionEnum=Action,
        )
        with mock.patch.dict(sys.modules, {"openg2p_registry_core.models": core_models}), \
                mock.patch.object(status, "follow_notice_status", mock.AsyncMock(return_value=True)) as follow, \
                mock.patch.object(status, "create_status_request", mock.AsyncMock()) as create:
            await pipeline_change_request._follow_profile_status("ing-1", lambda: session)
        return follow, create, session.committed

    async def test_update_profile_notice_triggers_status_request_without_verify_signature(self):
        classified = SimpleNamespace(
            change_request_id="cr-1", pipeline_action="UPDATE", partner_id="Crop_sown_partner_internal"
        )
        raw = SimpleNamespace(raw_data_json={"body": {"message": {"payload": notice("INACTIVE")}}})
        follow, _, committed = await self._run_hook(classified, raw)
        follow.assert_awaited_once()
        self.assertTrue(committed)
        self.assertEqual(follow.await_args.args[1]["farmer_reference"]["record_status"], "INACTIVE")
        self.assertEqual(follow.await_args.args[2].keywords["source_partner_id"], "Crop_sown_partner_internal")

    async def test_non_update_or_other_events_are_ignored(self):
        for classified, raw_json in (
            (SimpleNamespace(change_request_id=None, pipeline_action="UPDATE", partner_id="p"),
             {"body": {"message": {"payload": notice("INACTIVE")}}}),
            (SimpleNamespace(change_request_id="cr-1", pipeline_action="ADD", partner_id="p"),
             {"body": {"message": {"payload": notice("INACTIVE")}}}),
            (SimpleNamespace(change_request_id="cr-1", pipeline_action="UPDATE", partner_id="p"),
             {"body": {"message": {"payload": {**notice("INACTIVE"), "event_type": "other"}}}}),
        ):
            follow, _, committed = await self._run_hook(classified, SimpleNamespace(raw_data_json=raw_json))
            follow.assert_not_awaited()
            self.assertFalse(committed)

    async def test_worker_wrapper_is_installed_idempotently(self):
        from openg2p_registry_cropsown_extension import pipeline_change_request

        calls = []

        async def original(ingest_id):
            calls.append(ingest_id)

        worker_mod = _fake_module(
            "openg2p_registry_celery_worker.tasks.change_request_ingest_worker",
            _process_change_request_ingest_async=original,
            _session_maker=lambda: None,
        )
        # Mirror openg2p_registry_celery_worker/tasks/__init__.py:1, which shadows the submodule with the task object.
        tasks_pkg = _fake_module(
            "openg2p_registry_celery_worker.tasks",
            change_request_ingest_worker=SimpleNamespace(name="change_request_ingest_worker"),
        )
        with mock.patch.dict(sys.modules, {
            "openg2p_registry_celery_worker": _fake_module("openg2p_registry_celery_worker"),
            "openg2p_registry_celery_worker.tasks": tasks_pkg,
            "openg2p_registry_celery_worker.tasks.change_request_ingest_worker": worker_mod,
        }), mock.patch.object(pipeline_change_request, "_follow_profile_status", mock.AsyncMock()) as follow:
            self.assertTrue(pipeline_change_request._install_profile_status_hook())
            wrapped = worker_mod._process_change_request_ingest_async
            self.assertTrue(pipeline_change_request._install_profile_status_hook())
            self.assertIs(worker_mod._process_change_request_ingest_async, wrapped)
            await worker_mod._process_change_request_ingest_async("ing-42")
        self.assertEqual(calls, ["ing-42"])
        follow.assert_awaited_once_with("ing-42", worker_mod._session_maker)

    def test_missing_worker_hook_target_logs_error_and_does_not_crash(self):
        from openg2p_registry_cropsown_extension import pipeline_change_request

        for attrs in (
            {"_session_maker": lambda: None},
            {"_process_change_request_ingest_async": lambda ingest_id: None},
        ):
            worker_mod = _fake_module("openg2p_registry_celery_worker.tasks.change_request_ingest_worker", **attrs)
            tasks_pkg = _fake_module(
                "openg2p_registry_celery_worker.tasks",
                change_request_ingest_worker=SimpleNamespace(name="change_request_ingest_worker"),
            )
            with mock.patch.dict(sys.modules, {
                "openg2p_registry_celery_worker": _fake_module("openg2p_registry_celery_worker"),
                "openg2p_registry_celery_worker.tasks": tasks_pkg,
                "openg2p_registry_celery_worker.tasks.change_request_ingest_worker": worker_mod,
            }), self.assertLogs("cropsown-pipeline-change-request", level="ERROR") as logs:
                self.assertFalse(pipeline_change_request._install_profile_status_hook())
            self.assertTrue(any("Profile status hook skipped" in line for line in logs.output))


class FarmerStatusApprovalAndDateTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def test_after_approval_crop_sown_records_show_inactive_reason_and_new_intake_is_refused(self):
        from openg2p_registry_cropsown_extension.register_domain import models as domain_models
        from openg2p_registry_cropsown_extension.register_domain.services import G2PRegisterDomainServiceFarmer

        async with self.sessions.begin() as session:
            session.add(Farmer(internal_record_id="f-1", functional_record_id=FARMER, record_status="INACTIVE"))
            session.add(CropSown(internal_record_id="c-1", link_internal_record_id="f-1",
                                 farmer_id=FARMER, record_status="ACTIVE", record_status_reason=None))
            session.add(CropSown(internal_record_id="c-2", link_internal_record_id=None,
                                 farmer_id=FARMER, record_status="ACTIVE", record_status_reason=None))
            session.add(CropSown(internal_record_id="c-3", link_internal_record_id="f-1",
                                 farmer_id=FARMER, record_status="INACTIVE", record_status_reason="Closed"))

        service = G2PRegisterDomainServiceFarmer()
        cr = SimpleNamespace(section_id="cropsown_farmer_record_header", internal_record_id="f-1")
        with mock.patch.object(domain_models, "G2PRegisterFarmer", Farmer), \
                mock.patch.object(domain_models, "G2PRegisterCropSown", CropSown):
            async with self.sessions.begin() as session:
                await service.post_approve(cr, session)
            async with self.sessions() as session:
                c1 = await session.get(CropSown, "c-1")
                c2 = await session.get(CropSown, "c-2")
                c3 = await session.get(CropSown, "c-3")
                self.assertEqual(c1.record_status_reason, status.INACTIVE_REASON)
                self.assertEqual(c2.record_status_reason, status.INACTIVE_REASON)
                self.assertEqual(c3.record_status_reason, "Closed")
                held = await request.farmer_gate(session, FARMER, ask=False)
                self.assertIn("inactive in the Farmer Registry", held)

            # Reactivation clears only the inactive-farmer reason.
            async with self.sessions.begin() as session:
                farmer = await session.get(Farmer, "f-1")
                farmer.record_status = "ACTIVE"
                c2 = await session.get(CropSown, "c-2")
                c2.record_status_reason = "Manual note"
                await service.post_approve(cr, session)
            async with self.sessions() as session:
                self.assertIsNone((await session.get(CropSown, "c-1")).record_status_reason)
                self.assertEqual((await session.get(CropSown, "c-2")).record_status_reason, "Manual note")
                self.assertIsNone(await request.farmer_gate(session, FARMER, ask=False))

    def test_registration_date_stays_unchanged_on_status_or_update_event(self):
        from openg2p_registry_cropsown_extension.register_domain.services import G2PRegisterDomainServiceFarmer

        service = G2PRegisterDomainServiceFarmer()
        status_only = {"internal_record_id": "f-1", "edit_action": "UPDATE", "record_status": "INACTIVE"}
        identity_update = {"internal_record_id": "f-1", "edit_action": "UPDATE", "first_name": "Abebe"}
        new_farmer = {"edit_action": "ADD", "first_name": "Abebe"}
        asyncio.run(service.validate_domain_attributes([status_only, identity_update, new_farmer]))
        self.assertNotIn("registration_date", status_only)
        self.assertNotIn("registration_date", identity_update)
        self.assertEqual(new_farmer["registration_date"], date.today().isoformat())


if __name__ == "__main__":
    unittest.main()
