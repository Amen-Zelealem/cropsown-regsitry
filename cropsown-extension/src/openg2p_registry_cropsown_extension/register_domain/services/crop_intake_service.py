"""The intake and change-request services of the Crop registry.

CropIntakeService adds to the platform's intake service:

- the submission_id and the save's session, exposed to section-save validation. The
  platform calls ``validate_domain_attributes`` WITHOUT a DB session during a section
  save ("Next") and the child-section payload carries no submission id, so checks such
  as season consistency could not find the parent. The save stashes both in ContextVars;
- the Farmer check: when the Farmer is not yet in this registry's Farmer register, Submit asks the Farmer
  Registry to send it: the notice that names a farmer only goes through the platform's ingest service, whose
  enricher fetches the details. The intake is submitted, and is not approved until the farmer has arrived. The record keeps the IDs it was submitted with as its link;
- the required-field and direct-approval guards; a FAN with no Farmer ID takes its Farmer ID at Submit.
"""
import asyncio
import logging
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path

import httpx
from openg2p_fastapi_common.context import component_registry
from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
from openg2p_registry_core.services import G2PIngestService
from openg2p_registry_core.services.g2p_register_change_request_service import G2PRegisterChangeRequestService
from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService
from sqlalchemy import select

from ...direct_approval import DirectApprovalClosed
from ...pipeline_change_request import CHANGED_MODEL
from ...ingestion_pipeline.enricher_services.g2p_cropsown_enricher_services import (
    ACTIVE_STATUS, KNOWN_STATUSES, FarmerReferenceError, G2PFarmerRegistryEnricherService, explain, intake_identity,
    setting)
from ...required_intake import RequiredFieldsMixin

_logger = logging.getLogger("oan-crop-intake")

# Set for the duration of a single section save; read by resolve_production_season.
submission_ctx: ContextVar[str | None] = ContextVar("oan_crop_submission_id", default=None)
# The save's own session, for the same duration. The cross-section checks read through it
# (domain_validation_utils.intake_session), so they see what this transaction already
# wrote: ODK ingestion saves the Farmer identity and every section of a submission in one
# transaction, which a separate session cannot see before it is committed.
session_ctx: ContextVar[object | None] = ContextVar("oan_crop_intake_session", default=None)

# save_intake_form_submission_with_session(submission_id, section_id, section_payload,
# section_register_id, form_id, register_id, created_by, session, documents=None)
_SESSION_ARG = 6  # index of session in *args (after submission_id)
_SEASON_SECTIONS = {"cs_intake_season", "cs_common_intake_season"}


ROW_REQUIRED_CODE = "CROPSOWN_INTAKE_ROW_REQUIRED"
ROW_REQUIRED = ("The Crop Sown intake must hold exactly one crop record, so the farmer and the season cannot be "
                "checked. Check the intake form and submit again")


class CropIntakeRowError(Exception):
    """A Crop Sown submission without exactly one root row: never finalised unchecked."""


def _refuse(message):
    raise G2PRegistryException(code=G2PRegistryErrorCodes.INVALID_REQUEST.value[1], message=message)


async def service_bearer():
    """A service token for ingestion workers, which have no signed-in user, so the
    approval workflow can still be started for what they submit."""
    try:
        url = setting("AWE_TOKEN_URL")
        from urllib.parse import urlsplit
        parsed = urlsplit(url)
        if (parsed.username or parsed.password or parsed.query or parsed.fragment or
                not parsed.hostname or parsed.scheme not in {"http", "https"}):
            raise ValueError
        secret = Path(setting("AWE_CLIENT_SECRET_FILE")).read_text().strip()
        async with httpx.AsyncClient(timeout=8, follow_redirects=False) as client:
            response = await client.post(url, data={"grant_type": "client_credentials",
                "client_id": setting("AWE_CLIENT_ID"), "client_secret": secret})
            response.raise_for_status()
            token = response.json()["access_token"]
        if not isinstance(token, str) or not token.strip():
            raise ValueError
        return token
    except (TypeError, KeyError, ValueError, OSError, httpx.HTTPError):
        _refuse("Your sign-in could not be used to start the approval. Sign in again and try again")


def fetching_enabled() -> bool:
    return bool((setting("DCI_URL") or "").strip())


async def request_farmer(farmer_id: str) -> bool:
    """Put the notice that names this farmer only through the platform's ingest service; True when it was
    stored. Asking again within the same minute is the same message, so it is stored once."""
    if not fetching_enabled():
        return False
    minute = datetime.now(timezone.utc).isoformat(timespec="minutes")
    payload = {"event_id": f"submit:{farmer_id}:{minute}", "farmer_id": farmer_id,
               "event_type": "farmer-registry.farmer-profile.changed.v1"}
    # The message stays inside this registry: what is checked is the Farmer Registry's signed answer.
    header = {"sender_id": setting("SENDER_ID", ""), "signature": "this-registry"}
    try:
        await G2PIngestService.get_component().ingest_data(
            CHANGED_MODEL, {"body": {"header": header, "message": {"payload": payload}}})
        return True
    except Exception as error:  # noqa: BLE001 - Submit goes on; approval waits and asks again
        _logger.warning("Farmer could not be asked for: %s", type(error).__name__)
        return False


def _digits(value) -> str:
    return "".join(str(value or "").split())


async def local_farmer(session, farmer_id: str):
    """(FAN, record status) of the local Farmer with this Farmer ID, or None."""
    from ..models import G2PRegisterFarmer
    return (await session.execute(select(
        G2PRegisterFarmer.fayda_fan_id,
        G2PRegisterFarmer.record_status,
    ).where(
        G2PRegisterFarmer.functional_record_id == farmer_id,
        G2PRegisterFarmer.record_status.in_(KNOWN_STATUSES),
    ).order_by(G2PRegisterFarmer.record_status).limit(1))).first()


async def farmer_gate(session, farmer_id: str, fan: str | None = None, *, ask: bool = True) -> str | None:
    """The sentence that stops approval, or None when the Farmer is active here and its IDs agree.

    A Farmer this registry does not hold is asked for from the Farmer Registry when that is switched on, and
    refused outright when it is not (nothing else can vouch for it). An inactive Farmer is refused without
    asking the Farmer Registry again. A FAN that differs from the Farmer's own is refused, so a record
    cannot be linked to a Farmer by an ID that belongs to someone else. Without a FAN here to compare, the FAN
    entered is refused when another active Farmer here has it, or when the Farmer Registry has it under another
    Farmer or another one for this Farmer. Without an answer from there approval waits and Submit goes on."""
    local = await local_farmer(session, farmer_id)
    if local is None:
        if not fetching_enabled():
            return (f"The farmer {farmer_id} is not in this registry and fetching farmers from the Farmer Registry "
                    "is not switched on")
        if ask:
            try:  # refused by the Farmer Registry: no fetch will ever add the farmer, so say why
                await asyncio.to_thread(G2PFarmerRegistryEnricherService().search, farmer_id, fan)
            except FarmerReferenceError as error:
                return explain(str(error), {"farmer_id": farmer_id}, error.detail)  # no FAN: a worker logs this text
            await request_farmer(farmer_id)
        return f"The farmer {farmer_id} is being added from the Farmer Registry. Approve again in a minute"
    if local[1] != ACTIVE_STATUS:
        return explain("FARMER_REFERENCE_SOURCE_INACTIVE", {"farmer_id": farmer_id})
    own, fan = _digits(local[0]), _digits(fan)
    refused = f"The FAN entered does not belong to farmer {farmer_id}"
    if own or not fan:
        return refused if fan and fan != own else None
    from ..models import G2PRegisterFarmer as F
    if (await session.execute(select(F.functional_record_id).where(F.fayda_fan_id == fan,
            F.record_status == ACTIVE_STATUS, F.functional_record_id != farmer_id).limit(1))).first():
        return refused
    for ids in ((None, fan), (farmer_id, None)) if fetching_enabled() else ():
        try:
            found = await asyncio.to_thread(G2PFarmerRegistryEnricherService().search, *ids)
            return refused if found["farmer_id"] != farmer_id or _digits(found.get("fan")) not in ("", fan) else None
        except FarmerReferenceError as error:  # anything but "no such active farmer": no answer to rely on
            if str(error).removeprefix("FARMER_REFERENCE_") not in ("NOT_FOUND", "SOURCE_INACTIVE", "SOURCE_NOT_APPROVED"):
                return explain(str(error), {"farmer_id": farmer_id}, error.detail) if ask else None
    return None


async def registry_identity_problem(farmer_id: str, fayda_fan_id: str | None = None) -> str | None:
    """The sentence that stops Submit when the Farmer Registry says the Farmer is inactive or the FAN is not theirs.

    Asked only for a Farmer this registry does not hold yet, with or without a FAN. A Farmer the
    Farmer Registry does not have yet, or cannot be reached about, is left to the approval check."""
    try:
        await asyncio.to_thread(G2PFarmerRegistryEnricherService().search, farmer_id, fayda_fan_id)
    except FarmerReferenceError as error:
        code = str(error)
        if code == "FARMER_REFERENCE_SOURCE_INACTIVE":
            return explain(code, {"farmer_id": farmer_id})
        if code == "FARMER_REFERENCE_IDENTITY_MISMATCH":
            return explain(code, {"farmer_id": farmer_id, "fayda_fan_id": fayda_fan_id})
        _logger.info("Farmer not refused at Submit: %s", error)
    return None


class CropIntakeService(RequiredFieldsMixin, DirectApprovalClosed, G2PIntakeFormDataService):
    async def save_intake_form_submission_with_session(self, submission_id, *args, **kwargs):
        session = kwargs.get("session", args[_SESSION_ARG] if len(args) > _SESSION_ARG else None)
        token = submission_ctx.set(submission_id)
        session_token = session_ctx.set(session)
        try:
            return await super().save_intake_form_submission_with_session(
                submission_id, *args, **kwargs
            )
        finally:
            session_ctx.reset(session_token)
            submission_ctx.reset(token)

    async def _crop_root(self, submission_id, session):
        """(root intake row, sections) of a Crop Sown submission; (None, None) for any other
        register. A Crop Sown submission without exactly one root row raises CropIntakeRowError."""
        from ..models import G2PIntakeFormCropSown
        submission = await self._get_submission_or_error(submission_id, session)
        definition = await self._get_register_definition(submission.register_id, session)
        if definition.register_mnemonic != "CropSown":
            return None, None
        root = G2PIntakeFormCropSown
        rows = (await session.execute(select(root).where(root.submission_id == submission_id))).scalars().all()
        if len(rows) != 1:
            raise CropIntakeRowError
        return rows[0], await self._get_form_sections(submission.form_id, session)

    @staticmethod
    def _season_problem(row, sections):
        from .g2p_register_domain_service_crop_sown import validate_production_season_fields
        if any(section.section_mnemonic in _SEASON_SECTIONS for section in sections):
            try:
                validate_production_season_fields({"crop_year": row.crop_year,
                                                   "production_season": row.production_season})
            except G2PRegistryException as error:
                return "SUBMISSION_INCOMPLETE", error.message
        return None

    async def validate_submission_for_approval_with_session(self, submission_id, session):
        """Validate also checks what Submit checks about the production season, so one Validate lists every problem."""
        from openg2p_registry_core.schemas.intake_form import IntakeSubmissionValidationIssue

        result = await super().validate_submission_for_approval_with_session(submission_id, session)
        try:
            row, sections = await self._crop_root(submission_id, session)
        except CropIntakeRowError:
            result.issues.append(IntakeSubmissionValidationIssue(code=ROW_REQUIRED_CODE, message=ROW_REQUIRED + "."))
            result.is_valid = False
            return result
        if row is not None:
            problem = self._season_problem(row, sections)
            if problem:
                code, sentence = problem
                result.issues.append(IntakeSubmissionValidationIssue(
                    code=code, message=sentence if sentence[-1:] in ".!?" else sentence + "."))
            result.is_valid = not result.issues
        return result

    async def approval_hold(self, submission_id, session, ask=True):
        """Why this intake cannot be approved yet, or None. A Farmer that is still not here is asked for again."""
        try:
            row, _ = await self._crop_root(submission_id, session)
        except CropIntakeRowError:
            return ROW_REQUIRED
        if row is None:
            return None
        return await farmer_gate(session, row.farmer_id, row.fayda_fan_id, ask=ask)

    @staticmethod
    async def _fill_farmer_name(row, session):
        """A record entered without the Farmer's name or FAN takes them from the Farmer register: the intake list
        and the approval task show the name, and a search by FAN finds the record."""
        from ..models import G2PRegisterFarmer as F

        found = (await session.execute(select(F.farmer_name, F.fayda_fan_id).where(
            F.functional_record_id == row.farmer_id, F.record_status == "ACTIVE").limit(1))).first()
        for field, value in zip(("farmer_name", "fayda_fan_id"), found or ()):
            if value and not getattr(row, field):
                setattr(row, field, value)

    async def approve_submission_with_session(self, submission_id, session, approved_by=None):
        # The workflow engine's decision; the decision call is refused earlier (awe_proxy.py).
        held = await self.approval_hold(submission_id, session, ask=False)
        if held:
            _refuse(held)
        row, _ = await self._crop_root(submission_id, session)
        if row is not None:
            await self._fill_farmer_name(row, session)
        return await super().approve_submission_with_session(submission_id, session, approved_by)

    async def finalize_submission_with_session(self, submission_id, session, finalized_by=None,
                                                bearer_token=None, requester_sub=None):
        await self.ensure_form_complete(submission_id, session)
        try:
            row, sections = await self._crop_root(submission_id, session)
        except CropIntakeRowError:
            _refuse(ROW_REQUIRED)
        if row is not None:
            try:
                if not (declared := intake_identity({key: getattr(row, key, None) for key in ("farmer_id", "fayda_fan_id")})).get("farmer_id"):  # a FAN alone: the local Farmer first, else the Farmer Registry
                    from ..models import G2PRegisterFarmer as F
                    ids = set((await session.execute(select(F.functional_record_id).where(F.fayda_fan_id == declared["fayda_fan_id"], F.record_status == "ACTIVE", F.functional_record_id.is_not(None)))).scalars())
                    ids and len(ids) > 1 and _refuse(f"The FAN belongs to more than one active farmer here ({', '.join(sorted(ids))}); enter the Farmer ID")
                    declared["farmer_id"] = ids.pop() if ids else (await asyncio.to_thread(
                        G2PFarmerRegistryEnricherService().search, None, declared["fayda_fan_id"]))["farmer_id"]
            except FarmerReferenceError as error:
                _refuse(explain(str(error), {}, error.detail))  # no FAN: a worker logs this text
            for field, value in declared.items():
                setattr(row, field, value)
            await self._fill_farmer_name(row, session)
            problem = self._season_problem(row, sections)
            if problem:
                _refuse(problem[1])
            # A Farmer not here yet is asked for after checking the Farmer Registry and submitted; approval waits.
            held = await farmer_gate(session, row.farmer_id, row.fayda_fan_id, ask=False)
            if held and await local_farmer(session, row.farmer_id) is not None:
                _refuse(held)
            if held:
                # The Farmer is not here yet, so status and FAN are checked with the Farmer Registry now.
                problem = await registry_identity_problem(row.farmer_id, row.fayda_fan_id)
                if problem:
                    _refuse(problem)
                await request_farmer(row.farmer_id)
            await session.flush()
        if not bearer_token:
            # Ingestion workers have no human bearer; a narrowly scoped service
            # account submits the normal intake policy, never an admin fallback.
            bearer_token = await service_bearer()
        return await super().finalize_submission_with_session(submission_id, session, finalized_by,
            bearer_token=bearer_token, requester_sub=requester_sub)


class CropChangeRequestService(DirectApprovalClosed, G2PRegisterChangeRequestService):
    """Change requests are decided in their approval task, never approved directly."""


def _register(extension, base):
    """Put one instance of ``extension`` ahead of ``base`` in the component registry."""
    if any(isinstance(item, extension) for item in component_registry):
        return
    first = next((index for index, item in enumerate(component_registry) if isinstance(item, base)),
                 len(component_registry))
    component_registry.insert(first, extension())


def install():
    """Register the services ahead of the platform's. Idempotent; called by the API
    (app.py) and by the Celery worker (intake_worker.py), so ODK and other ingested
    intakes get the same checks as the web form."""
    _register(CropIntakeService, G2PIntakeFormDataService)
    _register(CropChangeRequestService, G2PRegisterChangeRequestService)
