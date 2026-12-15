import logging
from datetime import date

from openg2p_registry_core.services import G2PRegisterDomainService
from .calendar_utils import ethiopian_date_text

from .domain_compute_utils import (
    compute_season_parts,
    is_date_in_season,
)

from .planning_prefill import PLANNING_PREFILL, fill_from_planning
from .domain_validation_utils import as_float, parse_date, validation_error, field_label

_logger = logging.getLogger("g2p-register-domain-service")


class G2PRegisterDomainServiceCultivation(G2PRegisterDomainService):
    # Cultivation feeds the Harvest performance figures (harvest_metrics.py):
    # recalculate them when a cultivation row reaches the register or is changed.
    async def post_ingest(self, register_id, register_row, session):
        from .harvest_metrics import refresh_after_change
        await refresh_after_change(session, getattr(register_row, "link_internal_record_id", None))

    async def post_approve(self, change_request, session):
        from .harvest_metrics import refresh_after_change
        await refresh_after_change(session, change_request.internal_record_id)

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
            validate_alphabetical_name(record.get("local_name"), "Local name")
            validate_alphabetical_name(record.get("scientific_name"), "Scientific name")
            validate_mobile_number(record.get("da_mobile_number"), "Development agent mobile number")
            validate_mobile_number(record.get("supervisor_mobile_number"), "Supervisor mobile number")
            if not str(record.get("land_id") or "").strip():
                validation_error("Land ID is required in Cultivation / land preparation.")
            if not str(record.get("season") or "").strip():
                validation_error("Season is required in Cultivation / land preparation.")
            if not str(record.get("commodity") or "").strip():
                validation_error("Crop is required in Cultivation / land preparation.")
            # The map can hand back numbers; the columns hold text, as in Planning.
            for key in ("latitude", "longitude", "crop_latitude", "crop_longitude"):
                if isinstance(record.get(key), (int, float)) and not isinstance(record.get(key), bool):
                    record[key] = str(record[key])
            # "Is planning record created?" Yes: this farmer's Planning (same crop year
            # and season) must have the Land ID. No: the land details are entered here.
            from .domain_validation_utils import run_record_cross_validation
            await run_record_cross_validation(self._validate_planning_record_exists, record, session)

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
                        f"Season '{season}' in Cultivation details does not match the Production season '{prod_season}' specified in Farmer identity."
                    )
            from .domain_validation_utils import validate_water_source_for_season
            validate_water_source_for_season(record, prod_season)


            compute_season_parts(record)
            await self._validate_date_in_season_enhanced(record, "actual_cultivation_date", session)
            self._validate_actual_cultivation_date(record)
            self._validate_actual_crop_area(record)
            from .domain_validation_utils import validate_season_window
            validate_season_window(record)
            # Retired: the Actual cultivation date may be earlier than the Planned date in
            # Planning (land is often prepared before the planned date). The date stays checked
            # against the row's own Start and End date above.
            # if session:
            #     await self._validate_date_after_planning(record, session)
        self._validate_cumulative_actual_crop_area(active_records)
        self._validate_no_duplicate_commodity_season(active_records)
        # One Land ID, one location: within these rows, then against the intake's other
        # sections and the farmer's registered crop records.
        from .land_location import section_check, validate_rows_one_location
        validate_rows_one_location(active_records)
        from .domain_validation_utils import run_previous_section_validation
        await run_previous_section_validation(section_check("cultivations"), active_records, session)
        # Retired (see above): Cultivation date >= matching Planning date on Next.
        # from .domain_validation_utils import run_previous_section_validation
        # from .cropsown_intake_validation_service import validate_cultivation_against_planning
        # await run_previous_section_validation(validate_cultivation_against_planning, active_records, session)

    # Actual crop area within Total land area, as Planning checks its planned area
    # (g2p_register_domain_service_planning.py). These run on save and submit for every
    # channel (web, ODK, import, change request); the Crop Sown pre_approve check
    # (_check_crop_area_within_plot) never sees a Cultivation change. A row without a
    # land area (for example "Is planning record created?" = yes) is not compared.
    def _validate_actual_crop_area(self, record: dict) -> None:
        crop_area = as_float(record.get("actual_crop_area"))
        # Same row: an Actual crop area needs the Total land area it is part of (ODK
        # checks it on the phone).
        from .domain_validation_utils import is_blank
        if crop_area is not None and is_blank(record.get("land_area")):
            validation_error("Enter Total land area first: Actual crop area needs Total land area.")
        land_area = as_float(record.get("land_area"))
        if crop_area is not None and land_area is not None and land_area > 0 and crop_area > land_area + 1e-6:
            validation_error(
                f"Actual crop area ({crop_area:g} hectares) cannot be greater than Total land area ({land_area:g} hectares)."
            )

    def _validate_cumulative_actual_crop_area(self, records: list[dict]) -> None:
        by_land: dict[str, list[dict]] = {}
        for record in records:
            land_id = str(record.get("land_id") or "").strip()
            if land_id:
                by_land.setdefault(land_id, []).append(record)

        for land_id, land_records in by_land.items():
            total = sum(as_float(r.get("actual_crop_area")) or 0.0 for r in land_records)
            land_area = next(
                (as_float(r.get("land_area")) for r in land_records
                 if as_float(r.get("land_area")) is not None and as_float(r.get("land_area")) > 0),
                None,
            )
            if land_area is not None and total > land_area + 1e-6:
                validation_error(
                    f"Total actual crop area ({total:g} hectares) across all records for Land ID '{land_id}' "
                    f"exceeds Total land area ({land_area:g} hectares)."
                )


    async def _validate_planning_record_exists(self, record: dict, session) -> None:
        """Yes to "Is planning record created?": a Planning row with this Land ID exists
        for the same farmer, crop year and season (this intake's own Planning rows, the
        farmer's matching crop records, or the crop record being edited). When neither
        the intake nor the record can be told, nothing is refused. The land and crop
        details the row leaves empty are filled from that Planning row (the one of the
        same crop when there are several), so they are not entered twice."""
        answer = record.get("is_planning_record_created")
        if not (answer is True or str(answer).strip().lower() in ("true", "yes")):
            return
        land_id = str(record.get("land_id") or "").strip()
        if not land_id or session is None:
            return
        from sqlalchemy import text

        from .cropsown_intake_validation_service import get_master_records_for_submission

        columns = ", ".join(PLANNING_PREFILL)
        order = "ORDER BY (commodity = :commodity) DESC NULLS LAST"
        params = {"land": land_id, "commodity": str(record.get("commodity") or "").strip()}
        record_ids: list[str] = []
        submission_id = record.get("submission_id")
        if submission_id:
            found = (await session.execute(
                text(f"SELECT {columns} FROM g2p_intake_form_plannings WHERE submission_id = :sid "
                     f"AND TRIM(land_id) = :land {order} LIMIT 1"),
                {**params, "sid": str(submission_id)})).mappings().first()
            if found:
                fill_from_planning(record, found)
                return
            record_ids, _, _, _ = await get_master_records_for_submission(session, str(submission_id))
        if record.get("link_internal_record_id"):
            record_ids = [*record_ids, str(record["link_internal_record_id"])]
        if not submission_id and not record_ids:
            return
        if record_ids:
            found = (await session.execute(
                text(f"SELECT {columns} FROM g2p_register_plannings WHERE link_internal_record_id = ANY(:ids) "
                     f"AND record_status = 'ACTIVE' AND TRIM(land_id) = :land {order} LIMIT 1"),
                {**params, "ids": record_ids})).mappings().first()
            if found:
                fill_from_planning(record, found)
                return
        validation_error(
            f"No planning record found for Land ID '{land_id}' for this farmer in this crop year and season. "
            "Check the Land ID, or choose No for \"Is planning record created?\" and enter the land details."
        )

    def _validate_no_duplicate_commodity_season(self, records: list[dict]) -> None:
        seen: set[tuple[str, str, str]] = set()
        for record in records:
            commodity = str(record.get("commodity") or "").strip()
            season = str(record.get("season") or record.get("production_season") or "").strip()
            land_id = str(record.get("land_id") or "").strip()
            if not commodity:
                continue
            key = (commodity, season, land_id)
            if key in seen:
                validation_error(
                    "Duplicate commodity entries for the same season and land are not allowed"
                )
            seen.add(key)

    def _validate_actual_cultivation_date(self, record: dict) -> None:
        pass

    # Retired: the Actual cultivation date may be earlier than the Planned date in Planning.
    # Only the retired check above used these two methods; kept commented for reference.
    # async def _validate_date_after_planning(self, record: dict, session) -> None:
    #     cult_date = parse_date(record.get("actual_cultivation_date"))
    #     if cult_date is None:
    #         return

    #     planned_date = await self._resolve_planning_date(record, session)
    #     if planned_date is not None and cult_date < planned_date:
    #         crop_name = record.get("commodity") or ""
    #         crop_str = f" for Crop '{crop_name}'" if crop_name else ""
    #         validation_error(
    #             f"Cultivation date ({cult_date.strftime('%Y-%m-%d')}) cannot be earlier than "
    #             f"Planned date ({planned_date.strftime('%Y-%m-%d')}) from Crop planning{crop_str}."
    #         )

    # async def _resolve_planning_date(self, record: dict, session) -> date | None:
    #     if not session:
    #         return None
    #     land_id = str(record.get("land_id") or "").strip()
    #     commodity = record.get("commodity")
    #     submission_id = record.get("submission_id")
    #     link_internal_record_id = record.get("link_internal_record_id")
    #     internal_record_id = record.get("internal_record_id")
    #     fayda_fan_id = record.get("fayda_fan_id")

    #     if not commodity or not str(commodity).strip():
    #         return None

    #     from .domain_validation_utils import get_attribute_variants
    #     comm_variants = get_attribute_variants(commodity, "CROP_COMMODITY")

    #     from sqlalchemy import text

    #     if submission_id:
    #         query = "SELECT planned_date, commodity FROM g2p_intake_form_plannings WHERE submission_id = :sub_id"
    #         params = {"sub_id": submission_id}
    #         if land_id:
    #             query += " AND land_id = :land_id"
    #             params["land_id"] = land_id
    #         res = await session.execute(text(query), params)
    #         rows = res.fetchall()
    #         for r in rows:
    #             p_date, p_comm = r[0], r[1]
    #             if p_comm and any(v.upper() == str(p_comm).strip().upper() for v in comm_variants):
    #                 if p_date:
    #                     return parse_date(p_date)

    #     master_ids = set()
    #     if link_internal_record_id:
    #         master_ids.add(str(link_internal_record_id))
    #     if internal_record_id:
    #         res_root = await session.execute(
    #             text("SELECT internal_record_id::text FROM g2p_register_crop_sowns WHERE internal_record_id = :rec_id AND record_status = 'ACTIVE'"),
    #             {"rec_id": str(internal_record_id)}
    #         )
    #         if res_root.fetchone():
    #             master_ids.add(str(internal_record_id))
    #         else:
    #             res_child = await session.execute(
    #                 text("SELECT link_internal_record_id::text FROM g2p_register_cultivations WHERE internal_record_id = :rec_id"),
    #                 {"rec_id": str(internal_record_id)}
    #             )
    #             row_c = res_child.fetchone()
    #             if row_c and row_c[0]:
    #                 master_ids.add(str(row_c[0]))

    #     crop_year = record.get("crop_year")
    #     prod_season = record.get("production_season")

    #     if submission_id and (not fayda_fan_id or not crop_year or not prod_season):
    #         res_f = await session.execute(
    #             text("SELECT fayda_fan_id, crop_year, production_season FROM g2p_intake_form_crop_sowns WHERE submission_id = :sub_id"),
    #             {"sub_id": submission_id}
    #         )
    #         f_row = res_f.fetchone()
    #         if f_row:
    #             fayda_fan_id = fayda_fan_id or f_row[0]
    #             crop_year = crop_year or f_row[1]
    #             prod_season = prod_season or f_row[2]

    #     if fayda_fan_id:
    #         query_m = "SELECT internal_record_id::text, crop_year, production_season FROM g2p_register_crop_sowns WHERE fayda_fan_id = :fayda AND record_status = 'ACTIVE'"
    #         params_m = {"fayda": str(fayda_fan_id).strip()}
    #         if crop_year:
    #             query_m += " AND crop_year = :c_year"
    #             params_m["c_year"] = str(crop_year).strip()
    #         res_m = await session.execute(text(query_m), params_m)
    #         for r in res_m.fetchall():
    #             r_id, r_year, r_season = r[0], r[1], r[2]
    #             if prod_season and r_season:
    #                 p_clean = str(prod_season).replace("CROP_SEASON_", "").strip().upper()
    #                 r_clean = str(r_season).replace("CROP_SEASON_", "").strip().upper()
    #                 if p_clean == r_clean:
    #                     master_ids.add(str(r_id))
    #             else:
    #                 master_ids.add(str(r_id))

    #     if master_ids:
    #         query = "SELECT planned_date, commodity FROM g2p_register_plannings WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'"
    #         params = {"m_ids": list(master_ids)}
    #         if land_id:
    #             query += " AND land_id = :land_id"
    #             params["land_id"] = land_id
    #         res = await session.execute(text(query), params)
    #         rows = res.fetchall()
    #         for r in rows:
    #             p_date, p_comm = r[0], r[1]
    #             if p_comm and any(v.upper() == str(p_comm).strip().upper() for v in comm_variants):
    #                 if p_date:
    #                     return parse_date(p_date)

    #     if land_id:
    #         query = "SELECT planned_date, commodity FROM g2p_register_plannings WHERE land_id = :land_id AND record_status = 'ACTIVE' ORDER BY created_at DESC"
    #         res = await session.execute(text(query), {"land_id": land_id})
    #         rows = res.fetchall()
    #         for r in rows:
    #             p_date, p_comm = r[0], r[1]
    #             if p_comm and any(v.upper() == str(p_comm).strip().upper() for v in comm_variants):
    #                 if p_date:
    #                     return parse_date(p_date)

    #     return None

    #     return None

    async def _validate_date_in_season_enhanced(self, record: dict, field: str, session) -> None:
        value = parse_date(record.get(field))
        if value is None:
            return

        start_gc = parse_date(record.get("start_gc"))
        end_gc = parse_date(record.get("end_gc"))

        if (not start_gc or not end_gc) and session:
            start_gc, end_gc = await self._resolve_season_bounds(record, session)

        if start_gc and value < start_gc:
            validation_error(
                f"Cultivation date ({ethiopian_date_text(value)}) is before Season start date ({ethiopian_date_text(start_gc)})."
            )
        if end_gc and value > end_gc:
            validation_error(
                f"Cultivation date ({ethiopian_date_text(value)}) is after Season end date ({ethiopian_date_text(end_gc)})."
            )

        if not is_date_in_season(value, record.get("start_month"), record.get("start_day"),
                                 record.get("end_month"), record.get("end_day")):
            validation_error(f"{field_label(field)} is outside the season dates of this record")

    async def _resolve_season_bounds(self, record: dict, session) -> tuple[date | None, date | None]:
        start = parse_date(record.get("start_gc"))
        end = parse_date(record.get("end_gc"))
        if start and end:
            return start, end

        if not session:
            return start, end

        land_id = str(record.get("land_id") or "").strip()
        submission_id = record.get("submission_id")
        link_internal_record_id = record.get("link_internal_record_id")
        internal_record_id = record.get("internal_record_id")
        fayda_fan_id = record.get("fayda_fan_id")

        from sqlalchemy import text

        if submission_id:
            query = "SELECT start_gc, end_gc FROM g2p_intake_form_plannings WHERE submission_id = :sub_id"
            params = {"sub_id": submission_id}
            if land_id:
                query += " AND land_id = :land_id"
                params["land_id"] = land_id
            res = await session.execute(text(query), params)
            row = res.fetchone()
            if row and (row[0] or row[1]):
                s_val = parse_date(row[0]) if row[0] else start
                e_val = parse_date(row[1]) if row[1] else end
                return s_val, e_val

        master_ids = set()
        if link_internal_record_id:
            master_ids.add(str(link_internal_record_id))
        if internal_record_id:
            res_root = await session.execute(
                text("SELECT internal_record_id::text FROM g2p_register_crop_sowns WHERE internal_record_id = :rec_id AND record_status = 'ACTIVE'"),
                {"rec_id": str(internal_record_id)}
            )
            if res_root.fetchone():
                master_ids.add(str(internal_record_id))
            else:
                res_child = await session.execute(
                    text("SELECT link_internal_record_id::text FROM g2p_register_cultivations WHERE internal_record_id = :rec_id"),
                    {"rec_id": str(internal_record_id)}
                )
                row_c = res_child.fetchone()
                if row_c and row_c[0]:
                    master_ids.add(str(row_c[0]))

        crop_year = record.get("crop_year")
        prod_season = record.get("production_season")

        if submission_id and (not fayda_fan_id or not crop_year or not prod_season):
            res_f = await session.execute(
                text("SELECT fayda_fan_id, crop_year, production_season FROM g2p_intake_form_crop_sowns WHERE submission_id = :sub_id"),
                {"sub_id": submission_id}
            )
            f_row = res_f.fetchone()
            if f_row:
                fayda_fan_id = fayda_fan_id or f_row[0]
                crop_year = crop_year or f_row[1]
                prod_season = prod_season or f_row[2]

        if fayda_fan_id:
            query_m = "SELECT internal_record_id::text, crop_year, production_season FROM g2p_register_crop_sowns WHERE fayda_fan_id = :fayda AND record_status = 'ACTIVE'"
            params_m = {"fayda": str(fayda_fan_id).strip()}
            if crop_year:
                query_m += " AND crop_year = :c_year"
                params_m["c_year"] = str(crop_year).strip()
            res_m = await session.execute(text(query_m), params_m)
            for r in res_m.fetchall():
                r_id, r_year, r_season = r[0], r[1], r[2]
                if prod_season and r_season:
                    p_clean = str(prod_season).replace("CROP_SEASON_", "").strip().upper()
                    r_clean = str(r_season).replace("CROP_SEASON_", "").strip().upper()
                    if p_clean == r_clean:
                        master_ids.add(str(r_id))
                else:
                    master_ids.add(str(r_id))

        if master_ids:
            query = "SELECT start_gc, end_gc FROM g2p_register_plannings WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'"
            params = {"m_ids": list(master_ids)}
            if land_id:
                query += " AND land_id = :land_id"
                params["land_id"] = land_id
            res = await session.execute(text(query), params)
            row = res.fetchone()
            if row and (row[0] or row[1]):
                s_val = parse_date(row[0]) if row[0] else start
                e_val = parse_date(row[1]) if row[1] else end
                return s_val, e_val

        if land_id:
            query = "SELECT start_gc, end_gc FROM g2p_register_plannings WHERE land_id = :land_id AND record_status = 'ACTIVE' ORDER BY created_at DESC"
            res = await session.execute(text(query), {"land_id": land_id})
            row = res.fetchone()
            if row and (row[0] or row[1]):
                s_val = parse_date(row[0]) if row[0] else start
                e_val = parse_date(row[1]) if row[1] else end
                return s_val, e_val

        return start, end

    def construct_search_text(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing search text for cultivation")

        keys = [
            "functional_record_id",
            "land_id",
            "season",
            "commodity",
            "crop_category",
            "land_prep_method",
            "cultivation_type",
            "cropping_system",
            "actual_crop_area",
            "actual_seed_class",
            "actual_seed_source",
            "seed_variety",
            "actual_fertilizer_type",
            "water_source",
            "water_source_method",
            "water_source_frequency",
         ]
        search_text = []
        if extra:
            search_text.extend(str(item).strip() for item in extra if str(item).strip())
        for key in keys:
            val = payload.get(key)
            if isinstance(val, (list, tuple)):
                val = ",".join(str(v) for v in val if v is not None)
            if str(val or "").strip():
                search_text.append(str(val).strip())

        return " ".join(search_text).strip()

    def construct_record_name(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing record name for cultivation")

        keys = ["commodity", "land_prep_method", "actual_crop_area"]
        record_name = []
        if extra:
            record_name.extend(str(item).strip() for item in extra if str(item).strip())
        for key in keys:
            val = payload.get(key)
            if isinstance(val, (list, tuple)):
                val = ",".join(str(v) for v in val if v is not None)
            if str(val or "").strip():
                record_name.append(str(val).strip())

        return " ".join(record_name).strip()
