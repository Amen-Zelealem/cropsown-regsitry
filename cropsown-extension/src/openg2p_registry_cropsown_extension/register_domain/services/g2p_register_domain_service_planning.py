import logging
from datetime import date

from openg2p_registry_core.services import G2PRegisterDomainService

from .domain_compute_utils import (
    compute_season_parts,
    is_date_in_season,
)

from .domain_validation_utils import as_float, parse_date, validation_error, field_label
from .plain_text import planning_record_name

_logger = logging.getLogger("g2p-register-domain-service")


class G2PRegisterDomainServicePlanning(G2PRegisterDomainService):
    # Planning feeds the Harvest performance figures (harvest_metrics.py):
    # recalculate them when a planning row reaches the register or is changed.
    async def post_ingest(self, register_id, register_row, session):
        from .harvest_metrics import refresh_after_change
        await refresh_after_change(session, getattr(register_row, "link_internal_record_id", None))

    async def post_approve(self, change_request, session):
        from .harvest_metrics import refresh_after_change
        await refresh_after_change(session, change_request.internal_record_id)

    async def validate_domain_attributes(self, records: list[dict], session=None, **kwargs):
        from .field_rules import validate_record_fields
        await validate_record_fields(records, table=True)
        _logger.warning("VALIDATION RECORDS PAYLOAD: %s", records)
        from .domain_validation_utils import is_record_deleted
        active_records = [r for r in records if not is_record_deleted(r)]
        _logger.warning("ACTIVE RECORDS PAYLOAD: %s", active_records)
        for record in active_records:
            # The map can hand back numbers; the columns hold text, as on the crop record.
            for key in ("latitude", "longitude", "crop_latitude", "crop_longitude"):
                if isinstance(record.get(key), (int, float)) and not isinstance(record.get(key), bool):
                    record[key] = str(record[key])

            from .domain_validation_utils import validate_alphabetical_name, validate_mobile_number
            validate_alphabetical_name(record.get("farmer_name"), "Farmer name")
            validate_alphabetical_name(record.get("da_name"), "Development agent name")
            validate_alphabetical_name(record.get("supervisor_name"), "Supervisor name")
            validate_alphabetical_name(record.get("local_name"), "Local name")
            validate_alphabetical_name(record.get("scientific_name"), "Scientific name")
            validate_mobile_number(record.get("da_mobile_number"), "Development agent mobile number")
            validate_mobile_number(record.get("supervisor_mobile_number"), "Supervisor mobile number")
            if not str(record.get("land_id") or "").strip():
                validation_error("Land ID is required in Crop planning.")
            if not str(record.get("season") or "").strip():
                validation_error("Season is required in Crop planning.")
            if not str(record.get("commodity") or "").strip():
                validation_error("Crop is required in Crop planning.")

            from .domain_validation_utils import resolve_production_season
            prod_season = await resolve_production_season(record, session)

            season = record.get("season")
            if prod_season and season:
                p_clean = str(prod_season).replace("CROP_SEASON_", "").strip().upper()
                s_clean = str(season).replace("CROP_SEASON_", "").strip().upper()
                if p_clean != s_clean:
                    validation_error(
                        f"Season '{season}' in Crop planning details does not match the Production season '{prod_season}' specified in Farmer identity."
                    )
            from .domain_validation_utils import validate_water_source_for_season
            validate_water_source_for_season(record, prod_season)


            compute_season_parts(record)
            self._validate_date_in_season(record, "planned_date")
            self._validate_planned_area(record)
            self._validate_season_window(record)
            self._validate_planned_date(record)
        self._validate_cumulative_planned_area(active_records)
        self._validate_no_duplicate_commodity_season(active_records)
        # One Land ID, one location: within these rows, then against the intake's other
        # sections and the farmer's registered crop records.
        from .land_location import section_check, validate_rows_one_location
        validate_rows_one_location(active_records)
        from .domain_validation_utils import run_previous_section_validation
        await run_previous_section_validation(section_check("plannings"), active_records, session)

    def _validate_planned_area(self, record: dict) -> None:
        planned_area = as_float(record.get("planned_area"))
        if planned_area is not None and planned_area <= 0:
            validation_error("Planned crop area must be greater than zero")
        # Same row: a Planned crop area needs the Total land area it is part of (ODK
        # checks it on the phone).
        from .domain_validation_utils import is_blank
        if planned_area is not None and is_blank(record.get("land_area")):
            validation_error("Enter Total land area first: Planned crop area needs Total land area.")

        land_area = as_float(record.get("land_area"))
        if planned_area is not None and land_area is not None and land_area > 0:
            if planned_area > land_area:
                validation_error(f"Planned crop area ({planned_area} hectares) cannot be greater than Total land area ({land_area} hectares).")

    def _validate_season_window(self, record: dict) -> None:
        """End date on or after Start date (both given), on Next, submit, ODK, file
        import and change requests."""
        start, end = parse_date(record.get("start_gc")), parse_date(record.get("end_gc"))
        if start and end and end < start:
            validation_error("End date cannot be earlier than Start date.")

    def _validate_cumulative_planned_area(self, records: list[dict]) -> None:
        by_land: dict[str, list[dict]] = {}
        for record in records:
            land_id = str(record.get("land_id") or "").strip()
            if land_id:
                by_land.setdefault(land_id, []).append(record)

        for land_id, land_records in by_land.items():
            total_planned = sum(as_float(r.get("planned_area")) or 0.0 for r in land_records)
            land_area = next((as_float(r.get("land_area")) for r in land_records if as_float(r.get("land_area")) is not None and as_float(r.get("land_area")) > 0), None)
            if land_area is not None and land_area > 0 and total_planned > land_area + 1e-6:
                validation_error(
                    f"Total planned crop area ({total_planned:g} hectares) across all records for Land ID '{land_id}' "
                    f"exceeds Total land area ({land_area:g} hectares)."
                )

    def _validate_planned_date(self, record: dict) -> None:
        planned_date = parse_date(record.get("planned_date"))
        if planned_date is not None and planned_date.year > date.today().year + 1:
            validation_error("Planned date must not be more than one season ahead")

    def _validate_no_duplicate_commodity_season(self, records: list[dict]) -> None:
        seen: set[tuple[str, str, str]] = set()
        for record in records:
            commodity = str(record.get("commodity") or "").strip()
            season = str(record.get("season") or "").strip()
            land_id = str(record.get("land_id") or "").strip()
            if not commodity:
                continue
            key = (commodity, season, land_id)
            if key in seen:
                validation_error(
                    "Duplicate commodity entries for the same season and land are not allowed"
                )
            seen.add(key)

    def _validate_date_in_season(self, record: dict, field: str) -> None:
        """Odoo: `_check_season_crop_required` — the date must fall inside the
        season window carried on the record."""
        value = parse_date(record.get(field))
        if value is None:
            return
        if not is_date_in_season(value, record.get("start_month"), record.get("start_day"),
                                 record.get("end_month"), record.get("end_day")):
            validation_error(f"{field_label(field)} is outside the season dates of this record")

    def construct_search_text(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing search text for planning")

        keys = [
            "functional_record_id",
            "land_id",
            "season",
            "commodity",
            "crop_category",
            "local_name",
            "scientific_name",
            "plot_category",
            "cropping_system",
            "planned_area",
            "seed_class",
            "seed_source",
            "seed_variety",
            "planned_fertilizer_type",
            "water_source",
            "water_source_method",
            "water_source_frequency",
            "cluster_status",
        ]
        search_text = []
        if extra:
            search_text.extend(str(item).strip() for item in extra if str(item).strip())
        search_text.extend(
            str(payload.get(key) or "").strip()
            for key in keys
            if str(payload.get(key) or "").strip()
        )

        return " ".join(search_text).strip()

    def construct_record_name(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing record name for planning")

        return planning_record_name(payload, extra)
