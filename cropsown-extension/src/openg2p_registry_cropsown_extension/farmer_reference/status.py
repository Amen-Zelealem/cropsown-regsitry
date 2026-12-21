"""Follow a Farmer's status from the Farmer Registry's profile notice.

The platform turns an update notice into a change request on one section only (the Farmer identity
section: the classifier returns the first matching section pattern, celery worker
ingestion_classification_support.match_semantic_for_update, and the change request worker takes that one
section_id). A Farmer's status is bound only by the record status section, so the notice's record_status
never reached it. This sets it: one approved change request on the record status section, only when the
notice says ACTIVE or INACTIVE and the Farmer here says otherwise. Remove it when the platform can carry
one message to two sections.
"""
import logging
from importlib import import_module

from sqlalchemy import select

_logger = logging.getLogger("cropsown-farmer-status")

STATUSES = ("ACTIVE", "INACTIVE")
STATUS_SECTION_SUFFIX = "farmer_record_header"
PROFILE_EVENT = "farmer-registry.farmer-profile.v1"
INACTIVE_REASON = "Farmer inactive in the Farmer Registry"


def notice_status(notice):
    """(Farmer ID, status) a profile notice asks for; status is None unless ACTIVE or INACTIVE."""
    reference = notice.get("farmer_reference") if isinstance(notice, dict) else None
    if not isinstance(reference, dict):
        return None, None
    status = reference.get("record_status")
    return reference.get("farmer_id"), status if status in STATUSES else None


def notice_reason(notice):
    """Trimmed record_status_reason carried by a profile notice, or None."""
    reference = notice.get("farmer_reference") if isinstance(notice, dict) else None
    if not isinstance(reference, dict):
        return None
    reason = reference.get("record_status_reason")
    return reason.strip() if isinstance(reason, str) and reason.strip() else None


async def follow_notice_status(session, notice, create_request):
    """Ask create_request(session, farmer_internal_id, status[, reason=...]) when the status differs."""
    farmer_id, status = notice_status(notice)
    if status is None:
        return False
    farmer = (await session.execute(select(_farmer_model()).where(
        _farmer_model().functional_record_id == farmer_id,
        _farmer_model().record_status.in_(STATUSES)))).scalars().first()
    if farmer is None or farmer.record_status == status:
        return False
    reason = notice_reason(notice)
    await create_request(session, farmer.internal_record_id, status,
                         **({"reason": reason} if reason is not None else {}))
    return True


def _farmer_model():
    return import_module("openg2p_registry_extensions.register_domain.models").G2PRegisterFarmer


async def create_status_request(session, internal_record_id, status, *, source_partner_id, reason=None):
    """The native change request on the record status section, started like a pipeline one so the
    section's approval policy decides."""
    from openg2p_registry_core.models import (ApprovalStatusEnum, ChangeRequestSourceEnum, G2PRegisterChangeRequest,
                                             G2PRegisterChangeRequestPayload, G2PRegisterDefinition,
                                             G2PRegisterSection, G2PRegisterUITabSection)
    from openg2p_registry_core.schemas import ChangePayload, ChangeRequestRequestPayload
    from openg2p_registry_core.services import G2PAweIntegrationService
    from openg2p_registry_core.services.change_request_payload_utils import domain_fields_from_change_payload
    from openg2p_registry_core.services.g2p_register_change_request_service import G2PRegisterChangeRequestService

    definition = (await session.execute(select(G2PRegisterDefinition).where(
        G2PRegisterDefinition.register_mnemonic == "Farmer"))).scalar_one()
    bindings = (await session.execute(select(G2PRegisterSection, G2PRegisterUITabSection.tab_id).join(
        G2PRegisterUITabSection, G2PRegisterUITabSection.section_id == G2PRegisterSection.section_id).where(
            G2PRegisterSection.register_id == definition.register_id,
            G2PRegisterSection.section_register_id == definition.register_id,
            G2PRegisterSection.section_id.like("%" + STATUS_SECTION_SUFFIX)))).all()
    if len(bindings) != 1:
        raise RuntimeError("The Farmer record status section is not set up once")
    section, tab_id = bindings[0]
    pending = (await session.execute(select(G2PRegisterChangeRequestPayload.change_payload).join(
        G2PRegisterChangeRequest,
        G2PRegisterChangeRequest.change_request_id == G2PRegisterChangeRequestPayload.change_request_id).where(
            G2PRegisterChangeRequest.internal_record_id == internal_record_id,
            G2PRegisterChangeRequest.section_id == section.section_id,
            G2PRegisterChangeRequest.approval_status == ApprovalStatusEnum.PENDING.value))).scalars().all()
    if any(isinstance(item, dict) and item.get("record_status") == status
           for payload in pending for item in (payload or [])):
        _logger.info("Farmer %s: pending status change to %s already exists", internal_record_id, status)
        return None
    fields = {"record_status": status, "internal_record_id": internal_record_id, "edit_action": "UPDATE"}
    if isinstance(reason, str) and reason.strip():
        fields["record_status_reason"] = reason.strip()
    change = ChangePayload(**fields)
    request = ChangeRequestRequestPayload(
        register_id=definition.register_id, register_mnemonic="Farmer", tab_id=tab_id,
        section_id=section.section_id, section_register_id=definition.register_id,
        internal_record_id=internal_record_id, change_payload=[change])
    change_request = await G2PRegisterChangeRequestService.get_component().construct_change_request(
        request, section, "Farmer", "Farmer", source_partner_id=source_partner_id, created_by="system",
        change_request_source_override=ChangeRequestSourceEnum.INGESTION_PIPELINE.value, session=session)
    session.add(change_request)
    session.add(change_request._payload)
    await session.flush()
    await G2PAweIntegrationService.get_component().start_change_request_workflow(
        session, change_request, [domain_fields_from_change_payload(change)],
        bearer_token=None, requester="system", skip_awe_when_token_missing=True)
    _logger.info("Farmer %s: status change to %s requested", internal_record_id, status)
    return change_request.change_request_id
