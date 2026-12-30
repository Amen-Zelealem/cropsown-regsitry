"""Full exports: only with the permission and a reason, and always logged."""
import asyncio
import importlib
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_cropsown_extension import full_export as full  # noqa: E402
from seed_rows import rows  # noqa: E402
from sqlalchemy import create_engine, select, text  # noqa: E402
from sqlalchemy.dialects.postgresql import JSONB  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.ext.compiler import compiles  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402


@compiles(JSONB, "sqlite")
def _jsonb_on_sqlite(element, compiler, **kw):
    return "JSON"


BODY = {
    "request_header": {"sender_app_mnemonic": "t", "sender_app_url": "http://t", "request_id": "r",
                       "request_timestamp": "2026-12-28T10:00:00"},
    "request_body": {"request_payload": {"register_id": "f", "export_format": "XLSX",
                                         "reason": "  Audit of Bensa woreda  "}},
}


def _queue_row():
    return SimpleNamespace(export_id="e-1", register_id="f", requested_by="alex.carter", queued_at="now")


def _logged(run):
    statements = []
    run(SimpleNamespace(execute=statements.append))
    return [statement.compile().params for statement in statements]


def test_a_normal_export_is_not_logged_as_full():
    assert _logged(lambda connection: full._log_full_export(None, connection, _queue_row())) == []


def test_a_full_export_is_logged_with_who_and_why():
    def run(connection):
        with full.full_export(" Audit "):
            full._log_full_export(None, connection, _queue_row())
        full._log_full_export(None, connection, _queue_row())

    assert _logged(run) == [{"export_id": "e-1", "register_id": "f", "requested_by": "alex.carter",
                             "requested_at": "now", "reason": "Audit"}]


@pytest.mark.parametrize("reason", ["", "   ", None])
def test_no_full_export_without_a_reason(reason):
    with pytest.raises(ValueError), full.full_export(reason):
        pass


def _controller():
    pytest.importorskip("openg2p_registry_staff_api")
    return importlib.import_module("openg2p_registry_cropsown_extension.full_export_controller")


@pytest.mark.parametrize("reason", ["", "         short ", "x" * 501, None])
def test_the_api_refuses_a_missing_or_short_reason(reason):
    module = _controller()
    body = {**BODY, "request_body": {"request_payload": {**BODY["request_body"]["request_payload"], "reason": reason}}}
    with pytest.raises(ValueError):
        module.FullExportRequest.model_validate(body)


def test_the_route_asks_for_the_permission_and_the_data_policy():
    module = _controller()
    from iam_core.user_auth.decorators import get_required_permissions
    from iam_core.user_auth.enums import EndpointMetadataKey

    endpoint = module.FullExportController.export_full_register_records
    assert get_required_permissions(endpoint) == {"register:export", "register:export_full"}
    assert getattr(endpoint, EndpointMetadataKey.DATA_POLICY) is True


@pytest.mark.parametrize("state", [{}, {"permissions": None}, {"permissions": {"register:export"}},
                                   {"permissions": {"register:export_full"}}])
def test_the_handler_refuses_without_the_permissions(state):
    module = _controller()
    from openg2p_fastapi_common.errors.http_exceptions import ForbiddenError

    request = SimpleNamespace(state=SimpleNamespace(**state))
    handler = module.FullExportController.export_full_register_records
    with pytest.raises(ForbiddenError):
        asyncio.run(handler(None, request, module.FullExportRequest.model_validate(BODY)))


def _request_full_export(monkeypatch, *tables):
    """The route's handler and the platform's export service on a database with these tables."""
    module = _controller()
    pytest.importorskip("aiosqlite")
    monkeypatch.setitem(sys.modules, "openg2p_registry_extensions",
                        importlib.import_module("openg2p_registry_cropsown_extension"))
    from openg2p_fastapi_common.context import dbengine
    from openg2p_registry_staff_api.config import Settings
    from openg2p_registry_staff_api.helpers import RequestResponseHelper

    for component in (module.G2PRegisterExportService, RequestResponseHelper):
        monkeypatch.setattr(component, "get_component", classmethod(lambda cls: object.__new__(cls)))
    monkeypatch.setattr(Settings, "get_config", classmethod(lambda cls: SimpleNamespace(export_batch_size=500)))
    monkeypatch.setattr(module, "preferred_username_from_request", lambda request: "alex.carter")
    request = SimpleNamespace(state=SimpleNamespace(permissions={"register:export", "register:export_full"}))

    async def run():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        previous = dbengine.get()
        dbengine.set(engine)
        try:
            async with engine.begin() as connection:
                await connection.execute(text("CREATE TABLE g2p_register_definitions (register_id TEXT)"))
                await connection.execute(text("INSERT INTO g2p_register_definitions VALUES ('f')"))
                for table in tables:
                    await connection.run_sync(table.__table__.create)
            response = await module.FullExportController.export_full_register_records(
                None, request, module.FullExportRequest.model_validate(BODY))
            async with engine.connect() as connection:
                saved = [(await connection.execute(select(table.__table__))).mappings().all() for table in tables]
            return response, saved
        finally:
            await engine.dispose()
            dbengine.set(previous)

    return asyncio.run(run())


def test_a_full_export_request_is_queued_and_logged(monkeypatch):
    response, (queued, logged) = _request_full_export(
        monkeypatch, full.G2PRegisterExportDataQueue, full.FullExportLog)
    assert response.response_header.response_status.value == "SUCCESS"
    assert [(row["register_id"], row["requested_by"], row["export_format"], row["export_status"]) for row in queued] == [
        ("f", "alex.carter", "XLSX", "PENDING")]
    assert [dict(row) for row in logged] == [{
        "export_id": queued[0]["export_id"], "register_id": "f", "requested_by": "alex.carter",
        "requested_at": queued[0]["queued_at"], "reason": "Audit of Bensa woreda"}]


def test_a_full_export_that_cannot_be_logged_is_not_queued(monkeypatch):
    response, (queued,) = _request_full_export(monkeypatch, full.G2PRegisterExportDataQueue)
    assert response.response_header.response_status.value == "ERROR"
    assert queued == []


def _worker(monkeypatch, written):
    """The export worker with its masking, writing the Farmer ID of one farmer to `written`."""
    monkeypatch.setitem(sys.modules, "openg2p_registry_extensions",
                        importlib.import_module("openg2p_registry_cropsown_extension"))
    pytest.importorskip("openg2p_registry_celery_worker")
    worker = importlib.import_module("openg2p_registry_celery_worker.tasks.register_export_worker")
    from openg2p_registry_cropsown_extension import personal_data_masking as masking

    def process(session, queue_item):
        writer = SimpleNamespace(hierarchy=SimpleNamespace(
            ordered_registers=[SimpleNamespace(register_id="f", register_mnemonic="Farmer")]))
        worker.RegisterExportWriter.write_rows(writer, "f", [SimpleNamespace(farmer_id="FR-9000000001")])

    monkeypatch.setattr(worker.RegisterExportWriter, "write_rows",
                        lambda self, register_id, records: written.append(records[0].farmer_id))
    monkeypatch.setattr(worker, "_process_export", process)
    assert masking.install_exports()
    return worker


def test_nothing_is_written_before_the_log_table_exists(monkeypatch):
    written = []
    worker = _worker(monkeypatch, written)
    engine = create_engine("sqlite://")
    with Session(engine) as session:
        with pytest.raises(OperationalError):
            worker._process_export(session, SimpleNamespace(export_id="e-1"))
        assert written == []
        session.rollback()
        full.FullExportLog.__table__.create(session.connection())
        worker._process_export(session, SimpleNamespace(export_id="e-1"))
    engine.dispose()
    assert written == ["FR-90000*****"]


def test_every_label_of_the_export_window_is_in_every_language():
    window = Path(__file__).parents[2] / (
        "ui/staff-ui/overrides/src/features/export/register/components/ExportRecordsModal.tsx")
    labels = set(re.findall(r"\bt\('(\w+)'", window.read_text(encoding="utf-8")))
    assert {"export_personal_data", "export_masked", "export_full", "export_full_hint", "export_full_reason"} <= labels
    languages = rows("registry_languages")
    assert {language["language_code"] for language in languages} == {"am", "om", "ti", "en"}
    for language in languages:
        words = {**json.loads(language["core_translation"]), **json.loads(language["domain_translation"])}
        assert not labels - set(words), language["language_code"]
        assert "{min}" in words["export_full_reason"], language["language_code"]


def test_the_worker_writes_full_values_only_for_a_logged_export(monkeypatch):
    monkeypatch.setitem(sys.modules, "openg2p_registry_extensions",
                        importlib.import_module("openg2p_registry_cropsown_extension"))
    pytest.importorskip("openg2p_registry_celery_worker")
    worker = importlib.import_module("openg2p_registry_celery_worker.tasks.register_export_worker")
    from openg2p_registry_cropsown_extension import personal_data_masking as masking

    written = []

    def write_rows(self, register_id, rows):
        written.append(rows[0].farmer_id)

    def process(session, queue_item):
        writer = SimpleNamespace(hierarchy=SimpleNamespace(
            ordered_registers=[SimpleNamespace(register_id="f", register_mnemonic="Farmer")]))
        worker.RegisterExportWriter.write_rows(writer, "f", [SimpleNamespace(farmer_id="FR-9000000001")])
        if queue_item.export_id == "fails":
            raise RuntimeError

    monkeypatch.setattr(worker.RegisterExportWriter, "write_rows", write_rows)
    monkeypatch.setattr(worker, "_process_export", process)
    assert masking.install_exports()
    session = SimpleNamespace(get=lambda model, key: key in ("full", "fails") or None)
    worker._process_export(session, SimpleNamespace(export_id="full"))
    with pytest.raises(RuntimeError):
        worker._process_export(session, SimpleNamespace(export_id="fails"))
    worker._process_export(session, SimpleNamespace(export_id="normal"))
    assert written == ["FR-9000000001", "FR-9000000001", "FR-90000*****"]
