"""Make a change request raised by the ingestion pipeline go through approval.

The platform's Celery worker (registry-platform 1.2.2-rc.625), when it turns an UPDATE from the pipeline into
a change request, has two gaps that this module closes for the Celery worker only:

* it never creates the section payload validator that creating the request calls, so every pipeline
  change request fails with "'NoneType' object has no attribute 'validate'";
* it creates the request but never starts its approval workflow, so the request waits for ever. Here the
  workflow is started with the service token, the same call a staff-created request makes, so the
  policy bound to the section (awe_policy_configurations) decides how many levels of approval it needs,
  including none. Every approval request (this one and a staff-made one) carries two facts for that policy,
  set from the request and never from its payload: change_type, and source, which is "farmer-registry" only
  when the request came from the Farmer Registry's own signed message (source_partner_id).

Remove it when the platform does both itself.
"""
import importlib
import logging
from datetime import datetime
from functools import partial

_logger = logging.getLogger("cropsown-pipeline-change-request")

# The sender whose signature the platform verified (Partner Management). A policy may test the two facts every
# approval request carries (the identity binding lists them in context_field_names); this code decides nothing by
# them. They are written here, on the server, from the change request itself, for every way a request is made:
# whatever a client put under these names in a payload is discarded.
FARMER_REGISTRY_PARTNER = "PARTNER_FARMER_REGISTRY"
FARMER_REGISTRY_SOURCE = "farmer-registry"
IDENTITY_SECTION_ID = "cropsown_farmer_identity_section_01"
IGNORED_IDENTITY_KEYS = frozenset({"internal_record_id", "functional_record_id", "edit_action", "documents", "registration_date"})


def drop_record_identifier(item) -> None:
    """A change never rewrites which record it is about. The answer's template carries functional_record_id
    for the ADD path (the Farmer's functional ID is its Farmer ID); on an UPDATE the section does not allow it."""
    if isinstance(item, dict):
        item.pop("functional_record_id", None)
        return
    (getattr(item, "__pydantic_extra__", None) or {}).pop("functional_record_id", None)
    getattr(item, "model_fields_set", set()).discard("functional_record_id")


def _norm_value(field: str, value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            return None
        if field == "fayda_fan_id":
            return "".join(cleaned.split())
        if field == "gender":
            return cleaned.casefold()
        if field == "mobile_number":
            digits = "".join(ch for ch in cleaned if ch.isdigit())
            if digits.startswith("251") and len(digits) == 12:
                return digits[3:]
            if digits.startswith("0") and len(digits) == 10:
                return digits[1:]
            return digits or cleaned
        return cleaned
    return value


def _identity_changed(row: dict, farmer) -> bool:
    """True when an incoming identity field differs from the stored Farmer record."""
    return any(
        key not in IGNORED_IDENTITY_KEYS
        and _norm_value(key, value) != _norm_value(key, getattr(farmer, key, None))
        for key, value in row.items()
    )


def _use_in_place_of(extension, base) -> None:
    """Idempotent: one instance of the extension, at the position of the platform's own service, so
    get_component() on the platform class (and on the extension) finds it first."""
    from openg2p_fastapi_common.context import component_registry

    if extension in component_registry:
        component_registry.remove(extension)
    first = next((index for index, item in enumerate(component_registry) if isinstance(item, base)),
                 len(component_registry))
    component_registry.insert(first, extension)


def _extensions():
    """The two component classes, built when the platform is there (a no-op on a platform without them)."""
    from openg2p_registry_core.services import G2PAweIntegrationService
    from openg2p_registry_core.services.change_request_payload_utils import domain_fields_from_change_payload
    from openg2p_registry_core.services.g2p_change_request_worker_service import G2PChangeRequestWorkerService

    class ApprovalFactsAweIntegrationService(G2PAweIntegrationService):
        """Writes change_type and source of every approval request from the request itself, in every process.

        Whatever a client put under those names in a payload is discarded, so a staff edit can never claim to
        come from the Farmer Registry."""

        async def start_change_request_workflow(self, session, change_request, domain_fields, *args, **kwargs):
            source = (FARMER_REGISTRY_SOURCE
                      if getattr(change_request, "source_partner_id", None) == FARMER_REGISTRY_PARTNER
                      else "unverified")
            facts = {"change_type": "UPDATE" if getattr(change_request, "internal_record_id", None) else "ADD",
                     "source": source}
            cleaned = [{**{key: value for key, value in (item or {}).items() if key not in facts}, **facts}
                       for item in domain_fields or []]
            return await super().start_change_request_workflow(session, change_request, cleaned, *args, **kwargs)

    class PipelineChangeRequestWorkerService(G2PChangeRequestWorkerService):
        """A change request raised by the pipeline starts its approval workflow."""

        async def create_change_request(self, payload, session, source_partner_id=None, created_by=None,
                                        change_request_source=None):
            for item in payload.change_payload or []:
                drop_record_identifier(item)
            change_request = await super().create_change_request(
                payload, session, source_partner_id, created_by, change_request_source)
            await G2PAweIntegrationService.get_component().start_change_request_workflow(
                session,
                change_request,
                [domain_fields_from_change_payload(item) for item in payload.change_payload or []],
                bearer_token=None,
                requester=created_by,
                skip_awe_when_token_missing=True,
            )
            return change_request

    return G2PAweIntegrationService, ApprovalFactsAweIntegrationService, \
        G2PChangeRequestWorkerService, PipelineChangeRequestWorkerService


def protect_approval_facts() -> bool:
    """Register the approval-facts service (every process: API start-up in app.py, and install() below)."""
    try:
        base, extension, _, _ = _extensions()
    except ImportError:
        return False
    existing = base.get_component()
    if type(existing).__name__ != extension.__name__:
        _use_in_place_of(extension(), base)
    return True


async def _follow_profile_status(ingest_id: str, session_maker) -> None:
    """After a profile notice's UPDATE change request is created in the Celery worker (where AWE is
    configured), raise the companion change request on the record status section if the status changed."""
    from openg2p_registry_core.models import IncomingClassifiedData, IncomingRawDataPayload, PipelineActionEnum
    from .farmer_reference.status import PROFILE_EVENT, create_status_request, follow_notice_status

    try:
        async with session_maker() as session:
            classified = await session.get(IncomingClassifiedData, ingest_id)
            if (not classified or not classified.change_request_id
                    or classified.pipeline_action != PipelineActionEnum.UPDATE.value):
                return
            raw = await session.get(IncomingRawDataPayload, ingest_id)
            body = (raw.raw_data_json if raw else None) or {}
            notice = ((body.get("body") or {}).get("message") or {}).get("payload")
            if not isinstance(notice, dict) or notice.get("event_type") != PROFILE_EVENT:
                return
            if await follow_notice_status(
                session, notice, partial(create_status_request, source_partner_id=classified.partner_id)
            ):
                await session.commit()
    except Exception as error:
        _logger.error("Farmer status from the profile notice was not applied for ingest_id=%s: %s", ingest_id, type(error).__name__)


async def _handle_status_only_profile_update(ingest_id: str, session_maker, mark_failure=None) -> bool:
    """For a profile-notice UPDATE with no changed identity fields, skip the identity CR, raise only
    the Record status CR (if status changed), notify, and mark the ingest row processed."""
    from openg2p_registry_core.models import (G2PRegisterSection, IncomingClassifiedData,
                                             IncomingEnrichedTransformedData, IncomingRawDataPayload,
                                             PipelineActionEnum, ProcessStatusEnum)
    from .farmer_reference.status import PROFILE_EVENT, _farmer_model, create_status_request, follow_notice_status

    created_id = None
    try:
        async with session_maker() as session:
            classified = await session.get(IncomingClassifiedData, ingest_id)
            if (not classified or classified.change_request_id
                    or classified.pipeline_action != PipelineActionEnum.UPDATE.value
                    or classified.section_id != IDENTITY_SECTION_ID):
                return False
            raw = await session.get(IncomingRawDataPayload, ingest_id)
            body = (raw.raw_data_json if raw else None) or {}
            notice = ((body.get("body") or {}).get("message") or {}).get("payload")
            if not isinstance(notice, dict) or notice.get("event_type") != PROFILE_EVENT:
                return False
            enriched = await session.get(IncomingEnrichedTransformedData, ingest_id)
            section = await session.get(G2PRegisterSection, classified.section_id)
            farmer = (await session.get(_farmer_model(), classified.internal_record_id)
                      if classified.internal_record_id else None)
            full = enriched.transformed_data_json if enriched else None
            rows = full.get(section.section_mnemonic) if isinstance(full, dict) and section else None
            row = rows[0] if isinstance(rows, list) and rows and isinstance(rows[0], dict) else None
            if farmer is None or row is None or _identity_changed(row, farmer):
                return False
            created = []

            async def create(sess, internal_record_id, new_status, reason=None):
                cr_id = await create_status_request(
                    sess, internal_record_id, new_status, source_partner_id=classified.partner_id, reason=reason
                )
                if cr_id:
                    created.append(cr_id)

            await follow_notice_status(session, notice, create)
            if created:
                created_id = created[0]
                classified.change_request_id = created_id
            classified.ingestion_number_of_attempts = (classified.ingestion_number_of_attempts or 0) + 1
            classified.ingestion_status = ProcessStatusEnum.PROCESSED.value
            classified.ingestion_latest_error_code = None
            classified.ingestion_date_time = datetime.now()
            session.add(classified)
            await session.commit()
    except Exception as error:
        _logger.error("Status-only profile update failed for ingest_id %s: %s", ingest_id, type(error).__name__)
        if callable(mark_failure):
            await mark_failure(ingest_id, type(error).__name__, session_maker)
        raise RuntimeError(f"Status-only profile update failed: {type(error).__name__}") from None
    if created_id:
        try:
            from openg2p_registry_core.helpers.notification import NotificationHelper, NotificationWorkflow
            async with session_maker() as session:
                await NotificationHelper.dispatch_change_request_notification(
                    created_id, NotificationWorkflow.CHANGE_REQUEST_CREATED, session)
        except Exception as error:
            _logger.error("Notification failed for status change request %s: %s", created_id, type(error).__name__)
    return True


def _install_profile_status_hook() -> bool:
    """Wrap the Celery change-request worker so profile notices also trigger the status section CR."""
    try:
        worker = importlib.import_module("openg2p_registry_celery_worker.tasks.change_request_ingest_worker")
    except ImportError:
        return False
    original = getattr(worker, "_process_change_request_ingest_async", None)
    if not callable(original) or not hasattr(worker, "_session_maker"):
        _logger.error("Profile status hook skipped: %s lacks expected worker targets", worker)
        return False
    if getattr(original, "_cropsown_profile_status_hook", False):
        return True

    async def wrapped(ingest_id: str) -> None:
        mark_failure = getattr(worker, "_mark_change_request_ingest_failure", None)
        if not await _handle_status_only_profile_update(ingest_id, worker._session_maker, mark_failure):
            await original(ingest_id)
            await _follow_profile_status(ingest_id, worker._session_maker)

    wrapped._cropsown_profile_status_hook = True
    worker._process_change_request_ingest_async = wrapped
    return True


def install() -> bool:
    """The Celery worker: the section payload validator exists, and a pipeline change request is approved."""
    try:
        from openg2p_registry_core.services import G2PChangeRequestSectionPayloadService
        _, _, base, extension = _extensions()
    except ImportError:
        return False
    protect_approval_facts()
    if G2PChangeRequestSectionPayloadService.get_component() is None:
        G2PChangeRequestSectionPayloadService()
    if type(base.get_component()).__name__ != extension.__name__:
        _use_in_place_of(extension(), base)
        _logger.info("Pipeline change requests start their approval workflow")
    _install_profile_status_hook()
    return True
