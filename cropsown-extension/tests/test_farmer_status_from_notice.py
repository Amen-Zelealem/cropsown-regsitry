"""A Farmer's status follows the Farmer Registry's profile notice (record status section)."""
import asyncio
import sys
import traceback
import types
import unittest
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from sqlalchemy import Date, DateTime, Integer, JSON, String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from openg2p_registry_cropsown_extension import pipeline_change_request as status

FARMER = "FR-0123456789"
SEEDS = Path(__file__).parents[1] / "src" / "openg2p_registry_cropsown_extension" / "meta_data"


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    __tablename__ = "farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    functional_record_id: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    fayda_fan_id: Mapped[str] = mapped_column(String, nullable=True)
    fayda_fin: Mapped[str] = mapped_column(String, nullable=True)
    first_name: Mapped[str] = mapped_column(String, nullable=True)
    middle_name: Mapped[str] = mapped_column(String, nullable=True)
    last_name: Mapped[str] = mapped_column(String, nullable=True)
    gender: Mapped[str] = mapped_column(String, nullable=True)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=True)
    mobile_number: Mapped[str] = mapped_column(String, nullable=True)
    marital_status: Mapped[str] = mapped_column(String, nullable=True)
    registration_date: Mapped[date] = mapped_column(Date, nullable=True)


class CropSown(Base):
    __tablename__ = "crop_sown"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    link_internal_record_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)
    record_status_reason: Mapped[str] = mapped_column(String, nullable=True)


class RegisterDefinition(Base):
    __tablename__ = "register_definitions"
    register_id: Mapped[str] = mapped_column(String, primary_key=True)
    register_mnemonic: Mapped[str] = mapped_column(String)


class RegisterSection(Base):
    __tablename__ = "register_sections"
    section_id: Mapped[str] = mapped_column(String, primary_key=True)
    register_id: Mapped[str] = mapped_column(String)
    section_register_id: Mapped[str] = mapped_column(String)
    section_mnemonic: Mapped[str] = mapped_column(String)


class RegisterUITabSection(Base):
    __tablename__ = "register_ui_tab_sections"
    section_id: Mapped[str] = mapped_column(String, primary_key=True)
    tab_id: Mapped[str] = mapped_column(String, primary_key=True)


class RegisterChangeRequest(Base):
    __tablename__ = "register_change_requests"
    change_request_id: Mapped[str] = mapped_column(String, primary_key=True)
    internal_record_id: Mapped[str] = mapped_column(String)
    section_id: Mapped[str] = mapped_column(String)
    approval_status: Mapped[str] = mapped_column(String)


class RegisterChangeRequestPayload(Base):
    __tablename__ = "register_change_request_payloads"
    change_request_id: Mapped[str] = mapped_column(String, primary_key=True)
    change_payload: Mapped[list] = mapped_column(JSON)


class ClassifiedData(Base):
    __tablename__ = "incoming_classified_data"
    ingest_id: Mapped[str] = mapped_column(String, primary_key=True)
    change_request_id: Mapped[str] = mapped_column(String, nullable=True)
    pipeline_action: Mapped[str] = mapped_column(String)
    partner_id: Mapped[str] = mapped_column(String, nullable=True)
    section_id: Mapped[str] = mapped_column(String)
    internal_record_id: Mapped[str] = mapped_column(String, nullable=True)
    ingestion_number_of_attempts: Mapped[int] = mapped_column(Integer, default=0)
    ingestion_status: Mapped[str] = mapped_column(String)
    ingestion_latest_error_code: Mapped[str] = mapped_column(String, nullable=True)
    ingestion_date_time: Mapped[datetime] = mapped_column(DateTime, nullable=True)


class RawDataPayload(Base):
    __tablename__ = "incoming_raw_data_payloads"
    ingest_id: Mapped[str] = mapped_column(String, primary_key=True)
    raw_data_json: Mapped[dict] = mapped_column(JSON, nullable=True)


class EnrichedData(Base):
    __tablename__ = "incoming_enriched_data"
    ingest_id: Mapped[str] = mapped_column(String, primary_key=True)
    transformed_data_json: Mapped[dict] = mapped_column(JSON, nullable=True)


def notice(record_status, farmer_id=FARMER, reason=None):
    ref = {"farmer_id": farmer_id, "record_status": record_status}
    if reason is not None:
        ref["record_status_reason"] = reason
    return {"event_type": "farmer-registry.farmer-profile.v1", "farmer_id": farmer_id,
            "farmer_reference": ref}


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
        self.requests, self.reasons = [], []

    async def asyncTearDown(self):
        status._farmer_model = self.original_model
        await self.engine.dispose()

    async def follow(self, farmers, message):
        async def create(session, internal_record_id, new_status, *, source_partner_id, reason=None):
            self.requests.append((internal_record_id, new_status))
            self.reasons.append((source_partner_id, reason))
            return "cr-1"
        async with self.sessions.begin() as session:
            session.add_all([Farmer(internal_record_id=i, functional_record_id=f, record_status=s)
                             for i, f, s in farmers])
        async with self.sessions() as session:
            with mock.patch.object(status, "create_status_request", create):
                return await status.follow_notice_status(session, message, "partner-1")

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

    async def test_the_sender_and_the_reason_of_the_notice_are_carried(self):
        await self.follow([("a", FARMER, "ACTIVE")], notice("INACTIVE", reason="Moved out of district"))
        self.assertEqual(self.reasons, [("partner-1", "Moved out of district")])


class StatusPolicyTests(unittest.TestCase):
    def test_status_section_uses_the_same_approval_policy_as_the_identity_section(self):
        from farmer_approval_seed import bound_policy, policy_stages, workflow_stages_for

        policy_key = "registry.change_request.cropsown-farmer.default"
        for section_id in ("cropsown_farmer_identity_section_01", "cropsown_farmer_record_header"):
            binding = bound_policy(section_id)
            self.assertEqual(binding["policy_key"], policy_key)
            self.assertIsNone(binding["context_field_names"])
            self.assertEqual([stage["stage_order"] for stage in policy_stages(policy_key)], [1, 2])
            self.assertEqual(len(workflow_stages_for(section_id)), 2)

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

    async def _run_hook(self, classified, raw_payload, error=None):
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
                mock.patch.object(pipeline_change_request, "follow_notice_status",
                                  mock.AsyncMock(return_value="cr-2", side_effect=error)) as follow, \
                mock.patch.object(pipeline_change_request, "create_status_request", mock.AsyncMock()) as create:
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
        self.assertEqual(follow.await_args.args[2], "Crop_sown_partner_internal")

    async def test_a_failed_status_request_logs_the_error_type_and_no_field_value(self):
        from openg2p_registry_cropsown_extension import pipeline_change_request

        classified = SimpleNamespace(change_request_id="cr-1", pipeline_action="UPDATE", partner_id="p")
        raw = SimpleNamespace(raw_data_json={"body": {"message": {"payload": notice("INACTIVE")}}})
        with self.assertLogs(pipeline_change_request._logger, level="ERROR") as logs:
            await self._run_hook(classified, raw, error=RuntimeError(f"Abebe {FARMER}"))
        self.assertIn("ing-1: RuntimeError", logs.output[0])
        self.assertNotIn("Abebe", "\n".join(logs.output))
        self.assertNotIn("Traceback", "\n".join(logs.output))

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
        }), mock.patch.object(pipeline_change_request, "_handle_status_only_profile_update",
                               mock.AsyncMock(return_value=False)) as status_only, \
                mock.patch.object(pipeline_change_request, "_follow_profile_status", mock.AsyncMock()) as follow:
            self.assertTrue(pipeline_change_request._install_profile_status_hook())
            wrapped = worker_mod._process_change_request_ingest_async
            self.assertTrue(pipeline_change_request._install_profile_status_hook())
            self.assertIs(worker_mod._process_change_request_ingest_async, wrapped)
            await worker_mod._process_change_request_ingest_async("ing-42")
        self.assertEqual(calls, ["ing-42"])
        status_only.assert_awaited_once_with("ing-42", worker_mod._session_maker, None)
        follow.assert_awaited_once_with("ing-42", worker_mod._session_maker)

    async def _run_status_only_worker(
        self, farmer_row, transformed_row, msg, *,
        attempts=0, max_attempts=2, existing_pending_status=None, workflow_error=None,
    ):
        from sqlalchemy import select
        from openg2p_registry_cropsown_extension import pipeline_change_request

        engine = create_async_engine("sqlite+aiosqlite://")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        sessions = async_sessionmaker(engine, expire_on_commit=False)

        async with sessions.begin() as session:
            session.add(RegisterDefinition(register_id="reg-1", register_mnemonic="Farmer"))
            session.add_all([
                RegisterSection(section_id="cropsown_farmer_identity_section_01", register_id="reg-1",
                                section_register_id="reg-1", section_mnemonic="cs_farmer_identity"),
                RegisterSection(section_id="cropsown_farmer_record_header", register_id="reg-1",
                                section_register_id="reg-1", section_mnemonic="farmer_record_header"),
            ])
            session.add(RegisterUITabSection(section_id="cropsown_farmer_record_header", tab_id="tab-1"))
            session.add(farmer_row)
            if existing_pending_status is not None:
                session.add(RegisterChangeRequest(
                    change_request_id="cr-existing", internal_record_id=farmer_row.internal_record_id,
                    section_id="cropsown_farmer_record_header", approval_status="PENDING",
                ))
                session.add(RegisterChangeRequestPayload(
                    change_request_id="cr-existing",
                    change_payload=[{"record_status": existing_pending_status}],
                ))
            session.add(ClassifiedData(
                ingest_id="ing-99", change_request_id=None, pipeline_action="UPDATE",
                partner_id="Crop_sown_partner_internal",
                section_id="cropsown_farmer_identity_section_01",
                internal_record_id=farmer_row.internal_record_id,
                ingestion_number_of_attempts=attempts, ingestion_status="PROCESSING",
                ingestion_latest_error_code=None, ingestion_date_time=None,
            ))
            session.add(RawDataPayload(
                ingest_id="ing-99", raw_data_json={"body": {"message": {"payload": msg}}},
            ))
            session.add(EnrichedData(
                ingest_id="ing-99", transformed_data_json={"cs_farmer_identity": [transformed_row]},
            ))

        class FakeChangePayload:
            def __init__(self, **kwargs):
                self.__dict__.update(kwargs)

        class FakeRequestPayload:
            def __init__(self, **kwargs):
                self.__dict__.update(kwargs)

        awe_calls = []

        class FakeCRService:
            @classmethod
            def get_component(cls):
                return cls()

            async def construct_change_request(self, request_payload, section, *_args, **_kwargs):
                cr_id = "cr-status-1"
                cr = RegisterChangeRequest(
                    change_request_id=cr_id, internal_record_id=request_payload.internal_record_id,
                    section_id=section.section_id, approval_status="PENDING",
                )
                cr._payload = RegisterChangeRequestPayload(
                    change_request_id=cr_id,
                    change_payload=[dict(item.__dict__) for item in request_payload.change_payload],
                )
                return cr

        class FakeAwe:
            @classmethod
            def get_component(cls):
                return cls()

            async def start_change_request_workflow(self, _sess, cr, fields, **_kwargs):
                awe_calls.append((cr.change_request_id, fields))
                if workflow_error is not None:
                    raise workflow_error

        notifications = []

        class FakeNotificationHelper:
            @staticmethod
            async def dispatch_change_request_notification(cr_id, workflow, _sess):
                notifications.append((cr_id, workflow))

        async def mark_failure(ingest_id, error_message, session_maker):
            async with session_maker() as sess:
                row = await sess.get(ClassifiedData, ingest_id)
                if row.ingestion_number_of_attempts < max_attempts:
                    row.ingestion_number_of_attempts += 1
                    row.ingestion_status = "PENDING"
                else:
                    row.ingestion_status = "FAILED"
                row.ingestion_latest_error_code = error_message
                row.ingestion_date_time = datetime.now()
                sess.add(row)
                await sess.commit()

        core_models = _fake_module(
            "openg2p_registry_core.models",
            ApprovalStatusEnum=SimpleNamespace(PENDING=SimpleNamespace(value="PENDING")),
            ChangeRequestSourceEnum=SimpleNamespace(INGESTION_PIPELINE=SimpleNamespace(value="INGESTION_PIPELINE")),
            G2PRegisterChangeRequest=RegisterChangeRequest,
            G2PRegisterChangeRequestPayload=RegisterChangeRequestPayload,
            G2PRegisterDefinition=RegisterDefinition,
            G2PRegisterSection=RegisterSection,
            G2PRegisterUITabSection=RegisterUITabSection,
            IncomingClassifiedData=ClassifiedData,
            IncomingEnrichedTransformedData=EnrichedData,
            IncomingRawDataPayload=RawDataPayload,
            PipelineActionEnum=SimpleNamespace(UPDATE=SimpleNamespace(value="UPDATE")),
            ProcessStatusEnum=SimpleNamespace(PROCESSED=SimpleNamespace(value="PROCESSED")),
        )
        core_schemas = _fake_module(
            "openg2p_registry_core.schemas",
            ChangePayload=FakeChangePayload, ChangeRequestRequestPayload=FakeRequestPayload,
        )
        core_services = _fake_module("openg2p_registry_core.services", G2PAweIntegrationService=FakeAwe)
        payload_utils = _fake_module(
            "openg2p_registry_core.services.change_request_payload_utils",
            domain_fields_from_change_payload=lambda item: dict(item.__dict__),
        )
        cr_service_mod = _fake_module(
            "openg2p_registry_core.services.g2p_register_change_request_service",
            G2PRegisterChangeRequestService=FakeCRService,
        )
        notification_mod = _fake_module(
            "openg2p_registry_core.helpers.notification",
            NotificationHelper=FakeNotificationHelper,
            NotificationWorkflow=SimpleNamespace(CHANGE_REQUEST_CREATED="change_request.created"),
        )
        original_calls = []

        async def original(ingest_id):
            original_calls.append(ingest_id)

        worker_mod = _fake_module(
            "openg2p_registry_celery_worker.tasks.change_request_ingest_worker",
            _process_change_request_ingest_async=original,
            _mark_change_request_ingest_failure=mark_failure,
            _session_maker=sessions,
        )
        tasks_pkg = _fake_module(
            "openg2p_registry_celery_worker.tasks",
            change_request_ingest_worker=SimpleNamespace(name="change_request_ingest_worker"),
        )
        original_model = status._farmer_model
        status._farmer_model = lambda: Farmer
        raised = None
        try:
            with mock.patch.dict(sys.modules, {
                "openg2p_registry_core.models": core_models,
                "openg2p_registry_core.schemas": core_schemas,
                "openg2p_registry_core.services": core_services,
                "openg2p_registry_core.services.change_request_payload_utils": payload_utils,
                "openg2p_registry_core.services.g2p_register_change_request_service": cr_service_mod,
                "openg2p_registry_core.helpers.notification": notification_mod,
                "openg2p_registry_celery_worker": _fake_module("openg2p_registry_celery_worker"),
                "openg2p_registry_celery_worker.tasks": tasks_pkg,
                "openg2p_registry_celery_worker.tasks.change_request_ingest_worker": worker_mod,
            }), mock.patch.object(pipeline_change_request, "_follow_profile_status", mock.AsyncMock()) as follow:
                self.assertTrue(pipeline_change_request._install_profile_status_hook())
                try:
                    await worker_mod._process_change_request_ingest_async("ing-99")
                except Exception as err:
                    raised = err
                follow_count = follow.await_count
            async with sessions() as session:
                classified = await session.get(ClassifiedData, "ing-99")
                crs = (await session.execute(select(RegisterChangeRequest))).scalars().all()
                payloads = (await session.execute(select(RegisterChangeRequestPayload))).scalars().all()
        finally:
            status._farmer_model = original_model
            await engine.dispose()
        return original_calls, awe_calls, notifications, follow_count, classified, crs, payloads, raised

    async def test_status_only_deactivation_raises_single_status_request_with_reason(self):
        farmer_row = Farmer(
            internal_record_id="f-1", functional_record_id=FARMER, record_status="ACTIVE",
            farmer_id=FARMER, fayda_fan_id="1234567890123456", first_name="Abebe",
            middle_name="Kebede", last_name="Tadesse", gender="Male",
            date_of_birth=date(1985, 3, 15), mobile_number="912345678",
            marital_status="MARRIED", registration_date=date(2019, 4, 12),
        )
        transformed = {
            "functional_record_id": FARMER, "farmer_id": FARMER, "fayda_fan_id": "1234 5678 9012 3456",
            "first_name": "Abebe", "middle_name": "Kebede", "last_name": "Tadesse", "gender": "MALE",
            "date_of_birth": "1985-03-15", "mobile_number": "+251912345678", "marital_status": "MARRIED",
            "registration_date": "2019-04-12",
        }
        orig_calls, awe_calls, notifications, follow_count, classified, crs, payloads, raised = \
            await self._run_status_only_worker(
                farmer_row, transformed, notice("INACTIVE", reason="Deactivated by office")
            )
        self.assertIsNone(raised)
        self.assertEqual(orig_calls, [])
        self.assertEqual(follow_count, 0)
        self.assertEqual([cr.change_request_id for cr in crs], ["cr-status-1"])
        self.assertEqual(crs[0].section_id, "cropsown_farmer_record_header")
        self.assertEqual(payloads[0].change_payload[0]["record_status"], "INACTIVE")
        self.assertEqual(payloads[0].change_payload[0]["record_status_reason"], "Deactivated by office")
        self.assertEqual(awe_calls[0][1][0]["record_status_reason"], "Deactivated by office")
        self.assertEqual(notifications, [("cr-status-1", "change_request.created")])
        self.assertEqual(classified.change_request_id, "cr-status-1")
        self.assertEqual(classified.ingestion_status, "PROCESSED")
        self.assertEqual(classified.ingestion_number_of_attempts, 1)
        self.assertIsNone(classified.ingestion_latest_error_code)

    async def test_status_change_with_different_registration_date_raises_only_status_request(self):
        farmer_row = Farmer(
            internal_record_id="f-1", functional_record_id=FARMER, record_status="ACTIVE",
            farmer_id=FARMER, fayda_fan_id="1234567890123456", first_name="Abebe",
            middle_name="Kebede", last_name="Tadesse", gender="Male",
            date_of_birth=date(1985, 3, 15), mobile_number="912345678",
            marital_status="MARRIED", registration_date=date(2026, 12, 17),
        )
        transformed = {
            "functional_record_id": FARMER, "farmer_id": FARMER, "fayda_fan_id": "1234 5678 9012 3456",
            "first_name": "Abebe", "middle_name": "Kebede", "last_name": "Tadesse", "gender": "MALE",
            "date_of_birth": "1985-03-15", "mobile_number": "+251912345678", "marital_status": "MARRIED",
            "registration_date": "2026-12-10",
        }
        orig_calls, awe_calls, notifications, follow_count, classified, crs, payloads, raised = \
            await self._run_status_only_worker(farmer_row, transformed, notice("INACTIVE"))
        self.assertIsNone(raised)
        self.assertEqual(orig_calls, [])
        self.assertEqual(follow_count, 0)
        self.assertEqual([cr.section_id for cr in crs], ["cropsown_farmer_record_header"])
        self.assertEqual(payloads[0].change_payload[0]["record_status"], "INACTIVE")
        self.assertEqual(classified.change_request_id, "cr-status-1")
        self.assertEqual(classified.ingestion_status, "PROCESSED")

    async def test_status_only_failure_marks_row_pending_then_failed(self):
        for attempts, expected_status, expected_attempts in ((0, "PENDING", 1), (2, "FAILED", 2)):
            farmer_row = Farmer(
                internal_record_id="f-1", functional_record_id=FARMER, record_status="ACTIVE",
                farmer_id=FARMER, first_name="Abebe",
            )
            transformed = {"functional_record_id": FARMER, "farmer_id": FARMER, "first_name": "Abebe"}
            orig_calls, _, notifications, follow_count, classified, crs, _, raised = \
                await self._run_status_only_worker(
                    farmer_row, transformed, notice("INACTIVE"),
                    attempts=attempts, max_attempts=2, workflow_error=RuntimeError("workflow down"),
                )
            self.assertIsInstance(raised, RuntimeError)
            self.assertEqual(orig_calls, [])
            self.assertEqual(follow_count, 0)
            self.assertEqual(crs, [])
            self.assertEqual(notifications, [])
            self.assertEqual(classified.ingestion_status, expected_status)
            self.assertEqual(classified.ingestion_number_of_attempts, expected_attempts)
            self.assertEqual(classified.ingestion_latest_error_code, "RuntimeError")
            self.assertIsNotNone(classified.ingestion_date_time)

    async def test_status_only_failure_logs_the_error_type_and_no_field_value(self):
        from openg2p_registry_cropsown_extension import pipeline_change_request

        farmer_row = Farmer(
            internal_record_id="f-1", functional_record_id=FARMER, record_status="ACTIVE",
            farmer_id=FARMER, first_name="Abebe",
        )
        transformed = {"functional_record_id": FARMER, "farmer_id": FARMER, "first_name": "Abebe"}
        with self.assertLogs(pipeline_change_request._logger, level="ERROR") as logs:
            *_, classified, _, _, raised = await self._run_status_only_worker(
                farmer_row, transformed, notice("INACTIVE"), workflow_error=RuntimeError(f"Abebe {FARMER}"),
            )
        # What a traceback of the raised error would print, and what is stored on the incoming record.
        shown = "".join(traceback.format_exception(raised))
        text = "\n".join([*logs.output, shown, classified.ingestion_latest_error_code])
        self.assertIn("ing-99: RuntimeError", text)
        self.assertNotIn("Abebe", text)
        self.assertNotIn(FARMER, text)

    async def test_status_only_duplicate_pending_request_skips_create_and_notification(self):
        farmer_row = Farmer(
            internal_record_id="f-1", functional_record_id=FARMER, record_status="ACTIVE",
            farmer_id=FARMER, first_name="Abebe",
        )
        transformed = {"functional_record_id": FARMER, "farmer_id": FARMER, "first_name": "Abebe"}
        orig_calls, awe_calls, notifications, follow_count, classified, crs, _, raised = \
            await self._run_status_only_worker(
                farmer_row, transformed, notice("INACTIVE"), existing_pending_status="INACTIVE",
            )
        self.assertIsNone(raised)
        self.assertEqual(orig_calls, [])
        self.assertEqual(follow_count, 0)
        self.assertEqual(awe_calls, [])
        self.assertEqual(notifications, [])
        self.assertEqual([cr.change_request_id for cr in crs], ["cr-existing"])
        self.assertIsNone(classified.change_request_id)
        self.assertEqual(classified.ingestion_status, "PROCESSED")

    async def test_identity_change_still_runs_original_worker_and_status_hook(self):
        farmer_row = Farmer(
            internal_record_id="f-1", functional_record_id=FARMER, record_status="ACTIVE",
            farmer_id=FARMER, first_name="Abebe", date_of_birth=date(1985, 3, 15),
        )
        transformed = {"functional_record_id": FARMER, "farmer_id": FARMER, "first_name": "Kebede",
                       "date_of_birth": "1985-03-15"}
        orig_calls, awe_calls, notifications, follow_count, classified, crs, _, raised = \
            await self._run_status_only_worker(farmer_row, transformed, notice("INACTIVE"))
        self.assertIsNone(raised)
        self.assertEqual(orig_calls, ["ing-99"])
        self.assertEqual(awe_calls, [])
        self.assertEqual(notifications, [])
        self.assertEqual(crs, [])
        self.assertEqual(follow_count, 1)
        self.assertEqual(classified.ingestion_status, "PROCESSING")
        self.assertIsNone(classified.change_request_id)

    async def test_unchanged_identity_and_status_raises_no_requests_and_marks_processed(self):
        farmer_row = Farmer(
            internal_record_id="f-1", functional_record_id=FARMER, record_status="ACTIVE",
            farmer_id=FARMER, first_name="Abebe",
        )
        transformed = {"functional_record_id": FARMER, "farmer_id": FARMER, "first_name": "Abebe"}
        orig_calls, awe_calls, notifications, follow_count, classified, crs, _, raised = \
            await self._run_status_only_worker(farmer_row, transformed, notice("ACTIVE"))
        self.assertIsNone(raised)
        self.assertEqual(orig_calls, [])
        self.assertEqual(awe_calls, [])
        self.assertEqual(notifications, [])
        self.assertEqual(crs, [])
        self.assertEqual(follow_count, 0)
        self.assertIsNone(classified.change_request_id)
        self.assertEqual(classified.ingestion_status, "PROCESSED")

    def test_identity_changed_normalises_mobile_number_and_gender(self):
        from openg2p_registry_cropsown_extension.pipeline_change_request import _identity_changed

        farmer = Farmer(
            internal_record_id="f-1", functional_record_id=FARMER, record_status="ACTIVE",
            gender="Male", mobile_number="912345678", fayda_fan_id="1234567890123456",
            registration_date=date(2019, 4, 12),
        )
        for mobile in ("+251912345678", "+251 912-345-678", "251912345678", "0912345678", "912345678"):
            self.assertFalse(_identity_changed({"mobile_number": mobile}, farmer), mobile)
        self.assertTrue(_identity_changed({"mobile_number": "+251999999999"}, farmer))
        farmer_local = Farmer(internal_record_id="f-2", functional_record_id=FARMER, record_status="ACTIVE",
                              mobile_number="0912345678", gender="Female")
        self.assertFalse(_identity_changed({"mobile_number": "912345678", "gender": "FEMALE"}, farmer_local))
        self.assertFalse(_identity_changed({"gender": "MALE"}, farmer))
        self.assertTrue(_identity_changed({"gender": "FEMALE"}, farmer))
        self.assertFalse(_identity_changed({"fayda_fan_id": "1234 5678 9012 3456"}, farmer))
        self.assertFalse(_identity_changed({"registration_date": "2019-04-12"}, farmer))
        self.assertFalse(_identity_changed({"registration_date": "2020-01-01"}, farmer))
        self.assertTrue(_identity_changed({"registration_date": "2020-01-01", "gender": "FEMALE"}, farmer))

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
        from openg2p_registry_cropsown_extension.register_domain.services import crop_intake_service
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
                held = await crop_intake_service.farmer_gate(session, FARMER, ask=False)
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
                self.assertIsNone(await crop_intake_service.farmer_gate(session, FARMER, ask=False))

    async def test_farmer_without_local_fan_refuses_fan_held_by_another_active_farmer(self):
        from openg2p_registry_cropsown_extension.register_domain import models as domain_models
        from openg2p_registry_cropsown_extension.register_domain.services import crop_intake_service

        fan = "1234567890123456"
        other = "FR-0000000002"
        async with self.sessions.begin() as session:
            session.add_all([
                Farmer(internal_record_id="f-1", functional_record_id=FARMER, fayda_fan_id=None,
                       record_status="ACTIVE"),
                Farmer(internal_record_id="f-2", functional_record_id=other, fayda_fan_id=fan,
                       record_status="ACTIVE"),
            ])
        with mock.patch.object(domain_models, "G2PRegisterFarmer", Farmer), \
                mock.patch.object(crop_intake_service, "fetching_enabled", return_value=False):
            async with self.sessions() as session:
                held = await crop_intake_service.farmer_gate(session, FARMER, "1234 5678 9012 3456", ask=False)
                self.assertIn("does not belong", held)
                self.assertNotIn(fan, held)
                self.assertNotIn("1234 5678", held)
                self.assertNotIn(other, held)
            # Same FAN held by an INACTIVE other farmer is not refused.
            async with self.sessions.begin() as session:
                (await session.get(Farmer, "f-2")).record_status = "INACTIVE"
            async with self.sessions() as session:
                self.assertIsNone(await crop_intake_service.farmer_gate(session, FARMER, fan, ask=False))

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
