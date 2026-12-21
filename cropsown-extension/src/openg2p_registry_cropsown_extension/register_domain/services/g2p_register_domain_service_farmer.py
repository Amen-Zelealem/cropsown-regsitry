"""Domain service for the CropSown Farmer register.

Mirrors the Livestock registry's Farmer domain service: builds the farmer's
search_text and record_name, and fills ``farmer_name`` from name parts when the
intake form only captured first/middle/last.
"""
import logging
from datetime import date

from openg2p_registry_core.services import G2PRegisterDomainService
from ...farmer_reference.profile import FarmerReferenceError, validate_identity_fields
from .domain_validation_utils import validation_error

_logger = logging.getLogger("g2p-register-domain-service-farmer")

_SEARCH_FIELDS = [
    "functional_record_id", "farmer_id", "fayda_fan_id", "fayda_fin", "farmer_name",
    "first_name", "middle_name", "last_name", "mobile_number", "status",
    "region", "zone", "woreda", "kebele",
]


class G2PRegisterDomainServiceFarmer(G2PRegisterDomainService):

    async def validate_domain_attributes(self, records: list[dict], session=None, **kwargs):
        from .field_rules import validate_record_fields
        await validate_record_fields(records)
        for rec in records or []:
            try:
                validate_identity_fields(rec)
            except FarmerReferenceError as error:
                validation_error(str(error))
            self._fill_farmer_name(rec)
            if (not rec.get("registration_date")
                    and rec.get("edit_action") != "UPDATE"
                    and not rec.get("internal_record_id")):
                rec["registration_date"] = date.today().isoformat()
        return

    async def post_approve(self, change_request, session) -> None:
        """Reflect an approved Farmer status change on the farmer's active Crop Sown records."""
        from sqlalchemy import or_, select
        from ...farmer_reference.status import INACTIVE_REASON, STATUS_SECTION_SUFFIX
        from ..models import G2PRegisterCropSown, G2PRegisterFarmer

        section_id = getattr(change_request, "section_id", None) or ""
        if not section_id.endswith(STATUS_SECTION_SUFFIX):
            return
        farmer = await session.get(G2PRegisterFarmer, change_request.internal_record_id)
        if farmer is None:
            return
        conditions = [G2PRegisterCropSown.link_internal_record_id == farmer.internal_record_id]
        if farmer.functional_record_id:
            conditions.append(G2PRegisterCropSown.farmer_id == farmer.functional_record_id)
        rows = (await session.execute(select(G2PRegisterCropSown).where(
            G2PRegisterCropSown.record_status == "ACTIVE",
            or_(*conditions),
        ))).scalars().all()
        for row in rows:
            if farmer.record_status == "INACTIVE":
                row.record_status_reason = INACTIVE_REASON
            elif farmer.record_status == "ACTIVE" and row.record_status_reason == INACTIVE_REASON:
                row.record_status_reason = None

    def _fill_farmer_name(self, payload: dict) -> None:
        if payload.get("farmer_name"):
            return
        parts = [payload.get("first_name"), payload.get("middle_name"), payload.get("last_name")]
        name = " ".join(p for p in parts if p).strip()
        if name:
            payload["farmer_name"] = name

    def construct_search_text(self, payload: dict, extra: list[str] = None) -> str:
        self._fill_farmer_name(payload)
        values = [str(payload.get(k)) for k in _SEARCH_FIELDS if payload.get(k)]
        if extra:
            values.extend(str(e) for e in extra if e)
        return " ".join(values).strip()

    def construct_record_name(self, payload: dict, extra: list[str] = None) -> str:
        self._fill_farmer_name(payload)
        values = [str(payload.get(k)) for k in ["farmer_name", "farmer_id"] if payload.get(k)]
        return " ".join(values).strip() or str(payload.get("functional_record_id") or "")
