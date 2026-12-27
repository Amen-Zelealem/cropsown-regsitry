import logging

from openg2p_registry_core.services import G2PRegisterDomainService

from .domain_compute_utils import compute_cluster_area, compute_season_parts

from .domain_validation_utils import as_float, as_int, validation_error, field_label
from .cluster_common import ClusterRecordMixin

_logger = logging.getLogger("g2p-register-domain-service")


class G2PRegisterDomainServiceCultivationCluster(ClusterRecordMixin, G2PRegisterDomainService):
    async def validate_domain_attributes(self, records: list[dict], session=None, **kwargs):
        from .field_rules import validate_record_fields
        await validate_record_fields(records, table=True)
        from .domain_validation_utils import is_record_deleted
        active_records = [r for r in records if not is_record_deleted(r)]
        for record in active_records:

            from .domain_validation_utils import validate_alphabetical_name, validate_mobile_number
            validate_alphabetical_name(record.get("farmer_name"), "Farmer name")
            validate_alphabetical_name(record.get("da_name"), "Development agent name")
            validate_alphabetical_name(record.get("supervisor_name"), "Supervisor name")
            validate_mobile_number(record.get("da_mobile_number"), "Development agent mobile number")
            validate_mobile_number(record.get("supervisor_mobile_number"), "Supervisor mobile number")
            from .domain_validation_utils import resolve_production_season
            prod_season = await resolve_production_season(record, session)
            if prod_season and not record.get("production_season"):
                record["production_season"] = prod_season

            season = record.get("season")
            if prod_season and season:
                p_clean = str(prod_season).replace("CROP_SEASON_", "").strip().upper()
                s_clean = str(season).replace("CROP_SEASON_", "").strip().upper()
                if p_clean != s_clean:
                    validation_error(
                        f"Season '{season}' in Cultivation cluster details does not match the Production season '{prod_season}' specified in Farmer identity."
                    )
            from .domain_validation_utils import validate_water_source_for_season
            validate_water_source_for_season(record, prod_season)


            from .domain_compute_utils import compute_cluster_area, compute_season_parts

            compute_season_parts(record)
            compute_cluster_area(record)
            self._validate_cluster_area(record)
            self._validate_smallholders(record)
            self._validate_collected_land(record)
            self._validate_cluster_plan(record)
            self._validate_collected_by_combiner(record)
            from .domain_validation_utils import validate_date_in_window, validate_season_window
            validate_season_window(record)
            validate_date_in_window(record, "establishing_date", "Establishing date")
            # Not running: core passes no session on save, so this never ran. Kept for reference.
            # if session:
            #     await self._validate_land_id_matches_planning(record, session=session)
        self._validate_no_duplicate_cluster(active_records)
        # Retired: the Cultivation cluster date may be earlier than the Planning cluster date,
        # as for Cultivation rows. The dates stay checked against the row's own Start and End
        # date (End date >= Start date above).
        # from .domain_validation_utils import run_previous_section_validation
        # from .cropsown_intake_validation_service import validate_cultivation_cluster_against_planning
        # await run_previous_section_validation(validate_cultivation_cluster_against_planning, active_records, session)

    def _validate_cluster_area(self, record: dict) -> None:
        area = as_float(record.get("cluster_area_hectare"))
        if area is not None and area < 0:
            validation_error("Total cultivated area must not be negative")

    def _validate_smallholders(self, record: dict) -> None:
        for field in ("number_of_smallholders",):
            value = as_int(record.get(field))
            if value is not None and value < 0:
                validation_error(f"{field_label(field)} must not be negative")

    def _validate_collected_land(self, record: dict) -> None:
        area = as_float(record.get("cluster_area_hectare"))
        collected = as_float(record.get("collected_land"))
        if area is not None and collected is not None and collected > area:
            validation_error("Collected land must not be more than the total cultivated area")

    def _validate_cluster_plan(self, record: dict) -> None:
        timad = as_float(record.get("cluster_area_timad"))
        area = as_float(record.get("cluster_area_hectare"))
        plan = as_float(record.get("cluster_plan"))
        if area is not None and plan is not None and plan > area:
            validation_error(f"Actual planned area ({plan} hectares) must not be more than the total cultivated area ({area} hectares, calculated from {timad} timad)")

    def _validate_collected_by_combiner(self, record: dict) -> None:
        plan = as_float(record.get("cluster_plan"))
        combiner = as_float(record.get("collected_by_combiner"))
        if plan is not None and combiner is not None and combiner > plan:
            validation_error(f"Actual area collected by combine harvester ({combiner} hectares) must not be more than the actual planned area ({plan} hectares)")
