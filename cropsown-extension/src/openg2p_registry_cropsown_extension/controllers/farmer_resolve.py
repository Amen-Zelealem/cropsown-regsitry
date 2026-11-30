"""API for intake that arrives with a Fayda ID but no Farmer ID.

POST /oan/farmer-reference/resolve takes a FAN or a FIN and returns the Farmer
ID from the signed Farmer lookup (farmer_reference/resolve.py). The caller
needs the same permission as saving an intake submission, since it uses the
answer to fill one in. On a refusal, response_error_code carries the stable
Farmer-reference code (for example FARMER_REFERENCE_NOT_FOUND).
"""

import logging
from datetime import datetime

from fastapi import Request
from iam_core.user_auth.decorators import require_permissions
from openg2p_fastapi_common.controller import BaseController
from openg2p_fastapi_common.schemas import (
    G2PRequest,
    G2PRequestBody,
    G2PResponse,
    G2PResponseBody,
    G2PResponseHeader,
    G2PResponseStatus,
)
from pydantic import BaseModel

from ..farmer_reference.configuration import configured_lookup
from ..farmer_reference.profile import FarmerReferenceError
from ..farmer_reference.resolve import resolve_farmer_id

_logger = logging.getLogger("oan-farmer-resolve")

PERMISSION = "intakeSubmission:edit"
UNAVAILABLE = "FARMER_REFERENCE_LOOKUP_UNAVAILABLE"


class ResolvePayload(BaseModel):
    fayda_fan_id: str | None = None
    fayda_fin: str | None = None


class ResolveBody(G2PRequestBody):
    request_payload: ResolvePayload


class ResolveRequest(G2PRequest):
    request_body: ResolveBody


def _response(g2p_request: G2PRequest, payload: dict | None = None,
              code: str | None = None) -> G2PResponse:
    return G2PResponse(
        response_header=G2PResponseHeader(
            request_id=g2p_request.request_header.request_id,
            response_status=G2PResponseStatus.ERROR if code else G2PResponseStatus.SUCCESS,
            response_error_code=code,
            response_error_message=code,
            response_timestamp=datetime.now(),
        ),
        response_body=G2PResponseBody(response_payload=payload),
    )


class OANFarmerResolveController(BaseController):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.router.tags += ["/oan/farmer-reference"]
        self.router.add_api_route(
            "/oan/farmer-reference/resolve", self.resolve, methods=["POST"]
        )

    @require_permissions({PERMISSION})
    async def resolve(self, request: Request, g2p_request: ResolveRequest) -> G2PResponse:
        payload = g2p_request.request_body.request_payload
        try:
            result = await resolve_farmer_id(
                configured_lookup(),
                fayda_fan_id=payload.fayda_fan_id,
                fayda_fin=payload.fayda_fin,
            )
            return _response(g2p_request, result)
        except FarmerReferenceError as error:
            # The code names the refusal; it carries no identifier.
            return _response(g2p_request, code=str(error))
        except Exception:
            _logger.exception("Resolving a Farmer ID failed")
            return _response(g2p_request, code=UNAVAILABLE)
