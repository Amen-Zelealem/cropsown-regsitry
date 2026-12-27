"""Completes an iFarm activity before the template turns it into an intake.

The ingestion worker calls ``enrich(business_payload, session)`` without awaiting it, between
classification and the template (semantic patterns ifarm_to_crop_intake_*). A Farmer ID iFarm sent
is kept: approval checks it against the Farmer register. An activity with only a FAN (Fayda Alias
Number) gets its Farmer ID from the Farmer Registry's signed, consented search; Crop Sown does not
take a FIN. Its places are then moved to current kebele codes (ifarm_codes); the template
translates its other values. An activity deleted in iFarm, and any version of an activity that is
already an intake, is refused, for a person to handle: the pipeline cannot change an intake.
Anything refused raises with a sentence the Incoming Messages screen shows; the worker retries it,
then marks it failed.
"""
import copy
import logging
from typing import Dict

from openg2p_registry_core.interfaces import G2PPayloadEnricherInterface
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import ifarm_codes
from .g2p_cropsown_enricher_services import (
    FarmerReferenceError,
    G2PFarmerRegistryEnricherService,
    explain,
    normalize_farmer_id,
    normalize_uid,
)

_logger = logging.getLogger("g2p-payload-enricher-service")

FIN_LENGTH = 12
NO_ID = "The iFarm activity has neither a Farmer ID nor a Fayda Alias Number (FAN)"
FIN_ONLY = ("The iFarm activity has only a FIN. Crop Sown needs the Farmer ID or the 16-digit Fayda Alias "
            "Number (FAN): ask iFarm to send one of them")


class IFarmEnrichmentError(ValueError):
    """The activity's farmer could not be completed; the message is safe to show and to log."""


def _filled(value) -> bool:
    return value is not None and str(value).strip() != ""


def _digits(row: dict, field: str) -> str | None:
    return "".join(str(row[field]).split()) if _filled(row.get(field)) else None


def fayda_fan(row: dict) -> str | None:
    """The farmer row's FAN: ``fayda_fan_id``, or ``fayda_id`` unless that is a 12-digit FIN.

    Raises when the row has only a FIN, which Crop Sown does not take."""
    fan = _digits(row, "fayda_fan_id")
    other = _digits(row, "fayda_id")
    if not fan and other and len(other) != FIN_LENGTH:
        fan = other
    if not fan and (_digits(row, "fayda_fin") or other):
        raise IFarmEnrichmentError(FIN_ONLY)
    return fan


def _lookup_farmer_id(fan: str) -> str:
    try:
        reference = G2PFarmerRegistryEnricherService().search(None, fan)
    except FarmerReferenceError as error:
        code = str(error)
        _logger.warning("iFarm farmer not found by FAN: %s", code)
        raise IFarmEnrichmentError(explain(code, None, error.detail)) from None
    return normalize_farmer_id(reference["farmer_id"])


def enrich_activity(data: Dict, lookup=_lookup_farmer_id) -> Dict:
    """The activity with its farmer row's Farmer ID filled in; the input is left unchanged."""
    activity = copy.deepcopy(data)
    record = activity.get("record") if isinstance(activity.get("record"), dict) else None
    rows = record.get("crop_farmer_lookup") if record else None
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise IFarmEnrichmentError("The iFarm activity must name exactly one farmer (crop_farmer_lookup)")
    row = rows[0]
    try:
        if _filled(row.get("farmer_id")):
            row["farmer_id"] = normalize_farmer_id(str(row["farmer_id"]).upper())
            row.pop("fayda_fin", None)
            return activity
        fan = fayda_fan(row)
        if not fan:
            raise IFarmEnrichmentError(NO_ID)
        fan = normalize_uid(fan)
    except FarmerReferenceError as error:
        raise IFarmEnrichmentError(explain(str(error))) from None
    row["farmer_id"] = lookup(fan)
    row.pop("fayda_fin", None)
    return activity


def earlier_intake(session: Session, activity: Dict) -> str | None:
    """The event ID of a version of this activity that became an intake, under any message ID."""
    from openg2p_registry_core.models import IncomingClassifiedData, IncomingRawData, IncomingRawDataPayload

    record_id = activity.get("record_id")
    if not _filled(record_id):
        return None
    payload = IncomingRawDataPayload.raw_data_json[("body", "message", "payload")]
    return session.scalar(
        select(payload["event_id"].as_string())
        .join(IncomingRawData, IncomingRawData.ingest_id == IncomingRawDataPayload.ingest_id)
        .join(IncomingClassifiedData, IncomingClassifiedData.ingest_id == IncomingRawDataPayload.ingest_id)
        .where(
            payload["schema"].as_string() == activity.get("schema"),
            payload["record_id"].as_string() == str(record_id),
            IncomingClassifiedData.intake_form_submission_id.is_not(None),
        )
        .order_by(IncomingRawData.receipt_date_time)
        .limit(1)
    )


class IFarmEnricherService(G2PPayloadEnricherInterface):
    def enrich(self, data: Dict, session: Session) -> Dict:
        _logger.info("Processing IFarmEnricherService")
        name = data.get("record_code") or data.get("record_id")
        earlier = earlier_intake(session, data)
        if data.get("moment") == "deleted":
            if earlier:
                raise IFarmEnrichmentError(
                    f"The iFarm activity {name} was deleted in iFarm after it became an intake (event {earlier}). "
                    "Reject or correct that intake by hand."
                )
            raise IFarmEnrichmentError(f"The iFarm activity {name} was deleted in iFarm, so no intake is made from it.")
        if earlier:
            raise IFarmEnrichmentError(
                f"The iFarm activity {name} is already an intake (event {earlier}). Apply this version to it by hand."
            )
        return ifarm_codes.translate(enrich_activity(data))
