"""Accept retried Farmer Registry and iFarm deliveries once through the normal intake pipeline."""

import logging
import re
from collections.abc import Mapping
from contextvars import ContextVar
from functools import partial

from openg2p_fastapi_common.context import get_async_session_maker
from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
from openg2p_registry_core.models import DataModel, IncomingRawData, IncomingRawDataPayload
from openg2p_registry_core.services import G2PIngestService
from openg2p_registry_core.services.g2p_template_service import G2PTemplateService
from sqlalchemy import func, or_, select

from ..pipeline_change_request import _use_in_place_of
from .messages import explain
from .status import create_status_request, follow_notice_status

_logger = logging.getLogger("cropsown-farmer-ingest")
_sender = ContextVar("farmer_notice_sender", default=None)
PROFILE = "FARMER_REGISTRY_FARMER_PROFILE_V1"
PROFILE_EVENT = "farmer-registry.farmer-profile.v1"
SEARCH, IFARM = "FARMER_REGISTRY_SEARCH_RESPONSE_V1", "IFARM_TO_CROP_INTAKE"


class RepeatedDelivery(Exception):
    def __init__(self, correlation_id, template_store_id):
        self.result = correlation_id, template_store_id


def validate_farmer_id(*values):
    if any(not isinstance(value, str) or not re.fullmatch(r"FR-[0-9]{10}", value) for value in values):
        raise G2PRegistryException(
            code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1],
            message=explain("FARMER_REFERENCE_INVALID_FARMER_ID"),
        )


class FarmerIngestService(G2PIngestService):
    async def ingest_data(self, data_model_mnemonic, ingest_data, *args, **kwargs):
        sender = _sender.set(None)
        try:
            result = await super().ingest_data(data_model_mnemonic, ingest_data, *args, **kwargs)
            partner = _sender.get()
        except RepeatedDelivery as delivery:
            return delivery.result
        finally:
            _sender.reset(sender)
        await self._follow_status(ingest_data, kwargs.get("verify_signature"), partner)
        return result

    async def _follow_status(self, ingest_data, verified, sender):
        """A signed notice asks for the Farmer's status (see status.py). The change request names the verified
        sender, so the section's approval policy treats it like the identity update from the same notice.
        sender is set only when the message matched the Farmer profile data model, so the payload's own
        words never decide it."""
        notice = (((ingest_data or {}).get("body") or {}).get("message") or {}).get("payload")
        if (not verified or not sender or not isinstance(notice, dict)
                or notice.get("event_type") != PROFILE_EVENT):
            return
        try:
            async with get_async_session_maker()() as session:
                if await follow_notice_status(session, notice, partial(create_status_request, source_partner_id=sender)):
                    await session.commit()
        except Exception:
            _logger.exception("Farmer status from the notice was not applied")

    # Overrides a private platform method because the platform has no hook between receiving a
    # message and storing it. Remove this when the platform ignores a repeated message ID itself.
    async def _match_model_signature_pattern(self, data_model_id, ingest_data, session):
        match = await super()._match_model_signature_pattern(data_model_id, ingest_data, session)
        model = await session.get(DataModel, data_model_id)
        if model.data_model_mnemonic == PROFILE:
            _sender.set(match[0].partner_id)
        if model.data_model_mnemonic not in (PROFILE, SEARCH, IFARM):
            return match

        partner, _, _, key_path = match
        if key_path.is_list:
            return match
        message_id = self._match_message_id_pattern(ingest_data, key_path)
        prior_delivery = IncomingRawData.ingest_message_id == message_id
        if model.data_model_mnemonic == PROFILE:
            notice = match[2]
            reference = notice.get("farmer_reference") if isinstance(notice, Mapping) else None
            farmer_id = reference.get("farmer_id") if isinstance(reference, Mapping) else None
            stated_id = notice.get("farmer_id") if isinstance(notice, Mapping) else None
            validate_farmer_id(stated_id, farmer_id)
            if stated_id != farmer_id or not isinstance(message_id, str) or not message_id.strip():
                raise G2PRegistryException(
                    code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1],
                    message="The Farmer notice must have an event ID and matching Farmer IDs.",
                )
            # Also recognize deliveries stored before the key path used the event ID.
            prior_delivery = or_(
                prior_delivery,
                IncomingRawDataPayload.raw_data_json[("body", "message", "payload", "event_id")]
                .as_string() == message_id,
            )
        else:
            message = ingest_data["body"].get("message") or {}
            for response in message.get("search_response") or []:
                for record in (response.get("data") or {}).get("reg_records") or []:
                    validate_farmer_id((record.get("farmer_reference") or {}).get("farmer_id"))

        if not isinstance(message_id, str) or not message_id.strip():
            return match

        # The platform uses this same transaction to insert and commit the raw row.
        # Concurrent deliveries wait here, then see the committed original.
        lock_key = f"farmer-ingest:{partner.partner_id}:{data_model_id}:{message_id}"
        await session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(lock_key, 0))))
        earlier = await session.scalar(
            select(IncomingRawData.ingest_correlation_id)
            .join(IncomingRawDataPayload, IncomingRawDataPayload.ingest_id == IncomingRawData.ingest_id)
            .where(
                IncomingRawData.partner_id == partner.partner_id,
                IncomingRawData.data_model_id == data_model_id,
                prior_delivery,
            )
            .order_by(IncomingRawData.receipt_date_time, IncomingRawData.ingest_id)
            .limit(1)
        )
        if earlier is not None:
            template_store_id = None
            if model.response_template_document_id:
                template_store_id = await G2PTemplateService.get_component().resolve_template_store_id(
                    session, model.response_template_document_id
                )
            raise RepeatedDelivery(earlier, template_store_id)
        return match


def install():
    _use_in_place_of(FarmerIngestService(), G2PIngestService)
