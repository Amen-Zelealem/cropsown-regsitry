"""Transactional Farmer dependency orchestration, independent of delivery channel.

The caller supplies its active native transaction. No commits, network calls,
trusted shell Farmers or worker replacements occur here. Native CR construction
is an injected session-aware service; AWE delivery uses the committed outbox.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from hashlib import sha256
import json
from uuid import uuid4

from sqlalchemy import select, text

from .lookup import VerifiedFarmer
from .models import FarmerReference, FarmerReferenceRequest, FarmerSubmissionDependency, FarmerWorkflowOutbox
from .profile import (FarmerReferenceError, reference_identity, intake_identity, matches_declared_identity,
                      model_identity, same_identifier_kind, PHOTO_DOCUMENT_FIELD, PHOTO_FIELD, PROFILE_FIELDS)


def _json_profile(profile: dict) -> dict:
    # Canonical name whitespace belongs in the managed payload and its frozen
    # snapshot, not just a throwaway validation copy. Signed response provenance
    # still hashes the original authoritative response.
    name_fields = {"farmer_name"} | {part + suffix for part in ("first_name", "middle_name", "last_name")
                                   for suffix in ("", "_amh", "_other")}
    profile = {field: value.strip() if field in name_fields and isinstance(value, str) else value
               for field, value in profile.items()}
    return json.loads(json.dumps(profile, default=lambda value: value.isoformat() if isinstance(value, (date, datetime)) else _bad_value()))


def _bad_value():
    raise FarmerReferenceError("FARMER_REFERENCE_INVALID_PROFILE_VALUE")


def _source_part(profile: dict) -> dict:
    # The local photo document is set by onboarding, not by the source, so a
    # redelivered version compares without it.
    return {field: value for field, value in profile.items() if field != PHOTO_DOCUMENT_FIELD}


# The managed request that follows a farmer's status at the source: the Farmer
# registry closed (INACTIVE) or reopened (ACTIVE) the person this reference names.
STATUS_ACTION = "STATUS"
STATUS_REASON = {
    "INACTIVE": "Deactivated in the Farmer Registry",
    "ACTIVE": "Reactivated in the Farmer Registry",
}


def existing_farmer_refusal(rows, farmer_id: str, uid: str) -> str | None:
    """Why farmers already holding this Farmer ID or Fayda ID cannot be adopted.

    Adoption needs exactly one active, approved farmer holding exactly this
    pair. Each other case is told apart, so the submitter is not told about a
    duplicate when the one farmer found holds the Fayda ID under another
    Farmer ID (for example after the Farmer Registry registered the person
    again under a new Farmer ID). None means the farmer can be adopted.
    """
    if len(rows) != 1:
        return "FARMER_REFERENCE_EXISTING_IDENTITY_AMBIGUOUS"
    row = rows[0]
    held_farmer_id, held_uid = reference_identity(model_identity(row), preferred_identifier=uid)
    if held_farmer_id != farmer_id:
        return "FARMER_REFERENCE_EXISTING_FARMER_ID_DIFFERS"
    if held_uid != uid:
        return "FARMER_REFERENCE_EXISTING_FAYDA_ID_DIFFERS"
    if row.record_status != "ACTIVE" or not row.last_approved_at or not row.last_approved_by:
        return "FARMER_REFERENCE_EXISTING_FARMER_NOT_APPROVED"
    return None


class OnboardingService:
    def __init__(self, farmer_model, create_native_cr, store_photo=None, create_status_cr=None):
        self.farmer_model = farmer_model
        self.create_native_cr = create_native_cr
        # async (session, FarmerPhoto) -> local document id
        self.store_photo = store_photo
        # async (session, local_id, {record_status, record_status_reason}, created_by=) -> native CR
        self.create_status_cr = create_status_cr

    async def _with_photo(self, session, reference, source, profile: dict) -> dict:
        """Point the request at a local copy of the photo when the photo changed.

        The profile carries the photo's SHA-256. Unchanged: nothing to store.
        Removed at the source: the local photo is cleared. New: its bytes are
        stored in this registry's own document store first.
        """
        if PHOTO_FIELD not in profile:
            return profile
        farmer = await session.get(self.farmer_model, reference.local_farmer_id)
        wanted = profile[PHOTO_FIELD]
        if wanted == (getattr(farmer, PHOTO_FIELD, None) if farmer else None):
            return profile
        if wanted is None:
            return {**profile, PHOTO_DOCUMENT_FIELD: None}
        photo = getattr(source, "photo", None)
        if photo is None or photo.sha256 != wanted or self.store_photo is None:
            raise FarmerReferenceError("FARMER_REFERENCE_INVALID_PHOTO")
        return {**profile, PHOTO_DOCUMENT_FIELD: await self.store_photo(session, photo)}

    async def _lock_source(self, session, source_system: str, farmer_id: str):
        # Serializes the absent-row case as well as subsequent reference updates.
        # Locks belong to the caller's transaction and disappear on rollback.
        if session.bind.dialect.name == "postgresql":
            key = int.from_bytes(sha256((source_system + "\0" + farmer_id).encode()).digest()[:8], "big", signed=True)
            await session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": key})
        elif session.bind.dialect.name != "sqlite":
            raise FarmerReferenceError("FARMER_REFERENCE_UNSUPPORTED_DATABASE")

    def _validate_snapshot(self, source: VerifiedFarmer):
        # Only an internal verified lookup result enters here; no API trust flag.
        if not isinstance(source, VerifiedFarmer):
            raise FarmerReferenceError("FARMER_REFERENCE_VERIFIED_LOOKUP_REQUIRED")
        if (not source.source_system or not source.source_record_id or
                type(source.source_version) is not int or source.source_version <= 0 or
                not source.response_digest or set(source.profile) - PROFILE_FIELDS or
                PHOTO_DOCUMENT_FIELD in source.profile):
            raise FarmerReferenceError("FARMER_REFERENCE_INVALID_VERIFIED_SNAPSHOT")
        age = (datetime.now(timezone.utc) - source.fetched_at).total_seconds()
        if not -30 <= age <= 300:
            raise FarmerReferenceError("FARMER_REFERENCE_LOOKUP_EXPIRED")
        return reference_identity(source.profile)

    async def _reference(self, session, source: VerifiedFarmer, *, allow_create: bool):
        farmer_id, uid = self._validate_snapshot(source)
        await self._lock_source(session, source.source_system, farmer_id)
        reference = (await session.execute(select(FarmerReference).where(
            FarmerReference.source_system == source.source_system,
            FarmerReference.farmer_id == farmer_id).with_for_update())).scalar_one_or_none()
        if reference:
            if reference.source_record_id != source.source_record_id:
                raise FarmerReferenceError("FARMER_REFERENCE_SOURCE_ID_MISMATCH")
            source_identifier = reference_identity(source.profile, preferred_identifier=reference.uid)[1]
            if (reference.state != "APPROVED" and reference.uid != source_identifier
                    and same_identifier_kind(reference.uid, source_identifier)):
                raise FarmerReferenceError("FARMER_REFERENCE_PENDING_IDENTITY_CHANGED")
            return reference
        if not allow_create:
            # Kafka updates never onboard an unreferenced central Farmer.
            return None
        # Existing approved references can be adopted only by this verified exact
        # pair. Never pick an arbitrary row when identities are ambiguous.
        Farmer = self.farmer_model
        match = Farmer.farmer_id == farmer_id
        if uid:
            identity_column = Farmer.fayda_fin if len(uid) == 12 else Farmer.fayda_fan_id
            match = match | (identity_column == uid)
        rows = (await session.execute(select(Farmer).where(match).with_for_update())).scalars().all()
        local_id = None
        if rows:
            refusal = existing_farmer_refusal(rows, farmer_id, uid)
            if refusal:
                raise FarmerReferenceError(refusal)
            local_id = rows[0].internal_record_id
        reference = FarmerReference(reference_id=str(uuid4()), source_system=source.source_system,
            source_record_id=source.source_record_id, farmer_id=farmer_id, uid=uid,
            local_farmer_id=local_id or str(uuid4()), applied_version=0,
            state="APPROVED" if local_id else "PENDING")
        # Adoption does not assert an applied source version or overwrite an
        # already approved local profile. The next notification creates UPDATE.
        session.add(reference)
        await session.flush()
        return reference

    async def ensure_dependency(self, session, submission_id: str, source: VerifiedFarmer, *, requester="system"):
        reference = await self._reference(session, source, allow_create=True)
        if reference.state == "REJECTED":
            raise FarmerReferenceError("FARMER_REFERENCE_DEPENDENCY_REJECTED")
        source_identifier = reference_identity(source.profile, preferred_identifier=reference.uid)[1]
        if reference.uid != source_identifier and same_identifier_kind(reference.uid, source_identifier):
            raise FarmerReferenceError("FARMER_REFERENCE_LOCAL_IDENTITY_UPDATE_REQUIRED")
        # An alternate FIN/FAN kind may identify the same immutable source
        # person. Reuse its existing approved/pending reference without changing
        # that reference's approved profile or frozen ADD request. Retain the
        # signed lookup binding on this submission instead of inventing an ID.
        binding = {"basis": "signed_lookup", "identity": intake_identity(source.profile, require_farmer=True),
                   "source_system": source.source_system, "source_record_id": source.source_record_id,
                   "source_version": source.source_version, "response_digest": source.response_digest}
        existing = await session.get(FarmerSubmissionDependency, submission_id)
        if existing:
            if existing.reference_id != reference.reference_id:
                raise FarmerReferenceError("FARMER_REFERENCE_SUBMISSION_IDENTITY_CHANGED")
            return reference
        await self._open_add_request(session, reference, source, requester)
        session.add(FarmerSubmissionDependency(submission_id=submission_id, reference_id=reference.reference_id,
            farmer_request_id=reference.pending_add_request_id, identity_binding=binding))
        await session.flush()
        return reference

    async def _open_add_request(self, session, reference, source, requester):
        """The one pending ADD request of a not yet approved reference."""
        if reference.state != "APPROVED" and not reference.pending_add_request_id:
            request = await self._create_request(session, reference, source, "ADD", requester=requester)
            reference.pending_add_request_id = request.request_id

    async def ensure_first_reference(self, session, source: VerifiedFarmer, *, requester="system"):
        """Reference for a farmer announced by the Farmer registry, no intake needed.

        Same trust path as a typed Farmer ID: a verified lookup result queues the
        ADD request once; a repeat finds the pending reference and queues nothing.
        """
        reference = await self._reference(session, source, allow_create=True)
        if reference.state == "REJECTED":
            raise FarmerReferenceError("FARMER_REFERENCE_DEPENDENCY_REJECTED")
        source_identifier = reference_identity(source.profile, preferred_identifier=reference.uid)[1]
        if reference.uid != source_identifier and same_identifier_kind(reference.uid, source_identifier):
            raise FarmerReferenceError("FARMER_REFERENCE_LOCAL_IDENTITY_UPDATE_REQUIRED")
        await self._open_add_request(session, reference, source, requester)
        await session.flush()
        return reference

    async def _create_request(self, session, reference, source, action, *, requester="system"):
        profile = await self._with_photo(session, reference, source, _json_profile(dict(source.profile)))
        native_cr = await self.create_native_cr(session, reference.local_farmer_id, profile, action, created_by=requester)
        request = FarmerReferenceRequest(request_id=str(uuid4()), reference_id=reference.reference_id,
            native_cr_id=native_cr.change_request_id, source_version=source.source_version,
            action=action, state="PENDING", profile=profile, response_digest=source.response_digest)
        session.add(request)
        session.add(FarmerWorkflowOutbox(native_cr_id=native_cr.change_request_id, request_id=request.request_id,
            state="PENDING", attempts=0))
        await session.flush()
        return request

    async def queue_current_update(self, session, source: VerifiedFarmer):
        reference = await self._reference(session, source, allow_create=False)
        if not reference or reference.state != "APPROVED" or source.source_version <= reference.applied_version:
            return None
        existing = (await session.execute(select(FarmerReferenceRequest).where(
            FarmerReferenceRequest.reference_id == reference.reference_id,
            FarmerReferenceRequest.source_version == source.source_version,
            FarmerReferenceRequest.action == "UPDATE"))).scalar_one_or_none()
        if existing:
            # Rejected versions are also delivery-idempotent; no approval replay.
            if _source_part(existing.profile) != _json_profile(dict(source.profile)):
                raise FarmerReferenceError("FARMER_REFERENCE_SOURCE_VERSION_CONFLICT")
            return existing
        return await self._create_request(session, reference, source, "UPDATE")

    async def queue_status_change(self, session, source: VerifiedFarmer):
        """Follow the source's status for an approved reference: one managed STATUS request.

        Only a verified lookup pinned to the referenced person reaches here. The
        request is a change request on the Farmer record's status section and is
        approved like any other; nothing is changed before that approval. None
        when the local Farmer already has that status or the version is applied.
        """
        status = getattr(source, "record_status", None)
        if status not in STATUS_REASON or self.create_status_cr is None:
            raise FarmerReferenceError("FARMER_REFERENCE_INVALID_SOURCE_STATUS")
        reference = await self._reference(session, source, allow_create=False)
        if not reference or reference.state != "APPROVED" or source.source_version <= reference.applied_version:
            return None
        existing = (await session.execute(select(FarmerReferenceRequest).where(
            FarmerReferenceRequest.reference_id == reference.reference_id,
            FarmerReferenceRequest.source_version == source.source_version,
            FarmerReferenceRequest.action == STATUS_ACTION))).scalar_one_or_none()
        if existing:
            if existing.profile.get("record_status") != status:
                raise FarmerReferenceError("FARMER_REFERENCE_SOURCE_VERSION_CONFLICT")
            return existing
        farmer = await session.get(self.farmer_model, reference.local_farmer_id)
        if not farmer or not farmer.last_approved_at or farmer.record_status == status:
            return None
        change = {"record_status": status, "record_status_reason": STATUS_REASON[status]}
        native_cr = await self.create_status_cr(session, reference.local_farmer_id, change, created_by="system")
        request = FarmerReferenceRequest(request_id=str(uuid4()), reference_id=reference.reference_id,
            native_cr_id=native_cr.change_request_id, source_version=source.source_version,
            action=STATUS_ACTION, state="PENDING", profile=change, response_digest=source.response_digest)
        session.add(request)
        session.add(FarmerWorkflowOutbox(native_cr_id=native_cr.change_request_id, request_id=request.request_id,
            state="PENDING", attempts=0))
        await session.flush()
        return request

    async def require_approved_dependency(self, session, submission_id: str):
        dependency = await session.get(FarmerSubmissionDependency, submission_id)
        if not dependency:
            raise FarmerReferenceError("FARMER_REFERENCE_DEPENDENCY_REQUIRED")
        reference = await session.get(FarmerReference, dependency.reference_id)
        if reference.state != "APPROVED":
            code = "REJECTED" if reference.state == "REJECTED" else "PENDING"
            raise FarmerReferenceError("FARMER_REFERENCE_DEPENDENCY_" + code)
        binding = dependency.identity_binding
        if binding and (binding.get("source_system") != reference.source_system or
                        binding.get("source_record_id") != reference.source_record_id or
                        binding.get("identity", {}).get("farmer_id") != reference.farmer_id):
            raise FarmerReferenceError("FARMER_REFERENCE_SOURCE_ID_MISMATCH")
        farmer = await session.get(self.farmer_model, reference.local_farmer_id, with_for_update=True)
        if (not farmer or farmer.record_status != "ACTIVE" or
                not farmer.last_approved_at or not farmer.last_approved_by):
            raise FarmerReferenceError("FARMER_REFERENCE_APPROVED_LOCAL_REQUIRED")
        return farmer

    async def link_approved_dependency(self, session, submission_id: str, local_id: str, farmer_id: str | None, uid: str | None, *, fin: str | None = None, approved_domain_identity=None, approved_domain_record_id=None):
        """Later domain intake reuses its existing approved stable reference.

        The caller must derive local_id from the already approved domain row,
        never from a client-supplied link. No new onboarding or source lookup.
        """
        reference = (await session.execute(select(FarmerReference).where(
            FarmerReference.local_farmer_id == local_id).with_for_update())).scalar_one_or_none()
        if not reference or reference.state != "APPROVED":
            raise FarmerReferenceError("FARMER_REFERENCE_APPROVED_LOCAL_REQUIRED")
        declared = intake_identity({"farmer_id": farmer_id, "fayda_fan_id": uid, "fayda_fin": fin})
        farmer = await session.get(self.farmer_model, local_id)
        expected = approved_domain_identity if approved_domain_identity is not None else model_identity(farmer) if farmer else {}
        if not farmer or not matches_declared_identity(declared, expected):
            raise FarmerReferenceError("FARMER_REFERENCE_SUBMISSION_IDENTITY_CHANGED")
        binding = None
        if approved_domain_identity is not None:
            if not approved_domain_record_id:
                raise FarmerReferenceError("FARMER_REFERENCE_APPROVED_LOCAL_REQUIRED")
            binding = {"basis": "approved_domain", "identity": intake_identity(expected, require_farmer=True),
                       "source_system": reference.source_system, "source_record_id": reference.source_record_id,
                       "domain_record_id": approved_domain_record_id}
        existing = await session.get(FarmerSubmissionDependency, submission_id)
        if existing and existing.reference_id != reference.reference_id:
            raise FarmerReferenceError("FARMER_REFERENCE_SUBMISSION_IDENTITY_CHANGED")
        if not existing:
            session.add(FarmerSubmissionDependency(submission_id=submission_id, reference_id=reference.reference_id, identity_binding=binding))
            await session.flush()
        await self.require_approved_dependency(session, submission_id)
        return reference

    async def approval_guard(self, session, native_cr_id: str):
        request = (await session.execute(select(FarmerReferenceRequest).where(
            FarmerReferenceRequest.native_cr_id == native_cr_id))).scalar_one_or_none()
        if not request:
            raise FarmerReferenceError("FARMER_REFERENCE_MANAGED_REQUEST_REQUIRED")
        reference = await session.get(FarmerReference, request.reference_id, with_for_update=True)
        await session.refresh(request)
        if request.state != "PENDING" or request.source_version <= reference.applied_version:
            raise FarmerReferenceError("FARMER_REFERENCE_STALE_SOURCE_VERSION")
        if request.action == "ADD" and reference.state != "PENDING":
            raise FarmerReferenceError("FARMER_REFERENCE_ADD_ALREADY_RESOLVED")
        if request.action in ("UPDATE", STATUS_ACTION) and reference.state != "APPROVED":
            raise FarmerReferenceError("FARMER_REFERENCE_APPROVED_LOCAL_REQUIRED")
        return reference, request

    async def record_decision(self, session, native_cr_id: str, approved: bool):
        if approved:
            reference, request = await self.approval_guard(session, native_cr_id)
        else:
            # A stale pending UPDATE can still be rejected/closed. It must not
            # block newer native requests or roll back an already applied one.
            request = (await session.execute(select(FarmerReferenceRequest).where(
                FarmerReferenceRequest.native_cr_id == native_cr_id))).scalar_one_or_none()
            if not request:
                raise FarmerReferenceError("FARMER_REFERENCE_MANAGED_REQUEST_REQUIRED")
            reference = await session.get(FarmerReference, request.reference_id, with_for_update=True)
            await session.refresh(request)
            if request.state != "PENDING":
                if request.state == "REJECTED":
                    return
                raise FarmerReferenceError("FARMER_REFERENCE_REQUEST_ALREADY_RESOLVED")
        request.state = "APPROVED" if approved else "REJECTED"
        if approved and request.action == STATUS_ACTION:
            # The approved status change: the Farmer now carries the source's status.
            # Its identity and profile are untouched.
            farmer = await session.get(self.farmer_model, reference.local_farmer_id)
            if not farmer or farmer.record_status != request.profile.get("record_status"):
                raise FarmerReferenceError("FARMER_REFERENCE_APPROVED_LOCAL_REQUIRED")
            reference.applied_version = request.source_version
        elif approved:
            farmer = await session.get(self.farmer_model, reference.local_farmer_id)
            if (not farmer or farmer.record_status != "ACTIVE" or
                    not matches_declared_identity(request.profile, model_identity(farmer))):
                raise FarmerReferenceError("FARMER_REFERENCE_APPROVED_LOCAL_REQUIRED")
            reference.uid = reference_identity(request.profile, preferred_identifier=reference.uid)[1]
            reference.applied_version = request.source_version
            reference.state = "APPROVED"
        elif request.action == "ADD":
            reference.state = "REJECTED"
        await session.flush()
