"""Full exports: only with the permission and a reason, and always logged."""
import asyncio
import importlib
import sys
from types import SimpleNamespace

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_cropsown_extension import full_export as full  # noqa: E402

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
