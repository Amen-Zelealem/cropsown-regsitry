"""POST /register-data/export_full_register_records: the platform's export, unmasked, for one permission."""
import logging
from importlib.util import find_spec
from typing import Annotated

from fastapi import Request
from iam_core.user_auth.decorators import data_policy, require_permissions
from openg2p_fastapi_common.controller import BaseController
from openg2p_fastapi_common.errors.http_exceptions import ForbiddenError
from openg2p_fastapi_common.schemas import G2PRequest, G2PRequestBody
from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
from openg2p_registry_core.helpers.auth_token import preferred_username_from_request
from openg2p_registry_core.helpers.data_policy_request_helper import get_data_policies, get_data_policy_mnemonics
from openg2p_registry_core.schemas import (
    ExportRegisterRecordsRequestPayload,
    ExportRegisterRecordsResponse,
    ExportRegisterRecordsResponseBody,
)
from openg2p_registry_core.services import G2PRegisterExportService
from pydantic import StringConstraints

from .full_export import PERMISSION, full_export

_logger = logging.getLogger("oan-full-export")
PERMISSIONS = {"register:export", PERMISSION}


class FullExportPayload(ExportRegisterRecordsRequestPayload):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=500)]


class FullExportRequestBody(G2PRequestBody):
    request_payload: FullExportPayload


class FullExportRequest(G2PRequest):
    request_body: FullExportRequestBody


class FullExportController(BaseController):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.router.tags += ["/register-data"]
        self.router.prefix = "/register-data"
        self.router.add_api_route(
            "/export_full_register_records", self.export_full_register_records,
            responses={200: {"model": ExportRegisterRecordsResponse}}, methods=["POST"])

    @require_permissions(PERMISSIONS)
    @data_policy
    async def export_full_register_records(
        self, http_request: Request, export_request: FullExportRequest,
    ) -> ExportRegisterRecordsResponse:
        # The middleware checks this too; an app without it must refuse.
        if not PERMISSIONS <= set(getattr(http_request.state, "permissions", None) or ()):
            raise ForbiddenError()
        from openg2p_registry_staff_api.config import Settings
        from openg2p_registry_staff_api.helpers import RequestResponseHelper

        helper = RequestResponseHelper.get_component()
        try:
            requested_by = preferred_username_from_request(http_request)
            if not requested_by:
                raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1],
                                           message="Staff preferred_username is required")
            payload = export_request.request_body.request_payload
            search = export_request.request_body.pagination_request
            with full_export(payload.reason):
                queued = await G2PRegisterExportService.get_component().enqueue_export(
                    payload,
                    requested_by=requested_by,
                    policy_mnemonics=get_data_policy_mnemonics(http_request),
                    data_policies=get_data_policies(http_request),
                    batch_size=Settings.get_config().export_batch_size,
                    search_text=getattr(search, "search_text", None),
                    filter_by=getattr(search, "filter_by", None),
                    sort_by=getattr(search, "sort_by", None),
                )
            return helper.construct_success_response(
                ExportRegisterRecordsResponseBody(response_payload=queued), export_request)
        except Exception as error:
            _logger.error("Error in export_full_register_records: %s", error)
            return helper.construct_error_response(error, export_request)


def install() -> bool:
    """Only in the staff API: the partner API has no staff permissions to check."""
    if find_spec("openg2p_registry_staff_api") is None:
        return False
    FullExportController().post_init()
    return True
