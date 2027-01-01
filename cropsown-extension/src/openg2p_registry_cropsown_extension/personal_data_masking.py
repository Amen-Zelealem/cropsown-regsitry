"""Mask personal data in the platform's list answers and register exports (rules: personal_data.py)."""
import importlib
from contextvars import ContextVar
from functools import wraps
from importlib.util import find_spec

from .personal_data import MaskedExportRow, mask_list_row

LISTS = {
    "G2PRegisterDataControllerService": ("search_in_a_register",),
    "G2PRegisterChangerequestControllerService": ("search_in_change_request",),
    "G2PIntakeFormDataControllerService": (
        "search_in_intake_form_submissions", "search_in_inflight_intake", "search_in_register_and_inflight_intake"),
}
CROP_SOWN_AND_FARMER = {
    "6b06a95a-9a6c-5a33-a33d-c1625716c59c": "CropSown",
    "fa120001-0000-4000-8000-000000000001": "Farmer",
}

_full_export: ContextVar[bool] = ContextVar("cropsown_full_export", default=False)


def _masked_list(method):
    @wraps(method)
    async def masked(self, request, *args, **kwargs):
        rows, *paging = await method(self, request, *args, **kwargs)
        payload = getattr(request.request_body, "request_payload", None)
        register = CROP_SOWN_AND_FARMER.get(getattr(payload, "register_id", None), "")
        search_text = getattr(getattr(request.request_body, "pagination_request", None), "search_text", None)
        return [mask_list_row(row, register, search_text) for row in rows], *paging

    masked.masks_personal_data = True
    return masked


def install():
    """The staff API's lists. A platform without one of these methods must fail at start, not show full values."""
    from openg2p_registry_core import controller_services

    for service, methods in LISTS.items():
        cls = getattr(controller_services, service)
        for name in methods:
            method = getattr(cls, name)
            if not getattr(method, "masks_personal_data", False):
                setattr(cls, name, _masked_list(method))


def install_exports() -> bool:
    """The Celery worker's XLSX and CSV files, except an export in the log of full exports."""
    if find_spec("openg2p_registry_celery_worker") is None:
        return False
    from .full_export import is_full_export

    worker = importlib.import_module("openg2p_registry_celery_worker.tasks.register_export_worker")
    writer = worker.RegisterExportWriter
    write_rows, process_export = writer.write_rows, worker._process_export
    if getattr(write_rows, "masks_personal_data", False):
        return True

    @wraps(write_rows)
    def masked(self, register_id, rows):
        if _full_export.get():
            return write_rows(self, register_id, rows)
        register = next(r.register_mnemonic for r in self.hierarchy.ordered_registers if r.register_id == register_id)
        return write_rows(self, register_id, [MaskedExportRow(row, register) for row in rows])

    @wraps(process_export)
    def process(session, queue_item):
        token = _full_export.set(is_full_export(session, queue_item.export_id))
        try:
            return process_export(session, queue_item)
        finally:
            _full_export.reset(token)

    masked.masks_personal_data = True
    writer.write_rows = masked
    worker._process_export = process
    return True
