import logging
from datetime import date

from openg2p_registry_core.services import G2PRegisterDomainService
from .calendar_utils import ethiopian_date_text

from .domain_validation_utils import as_float, parse_date, validation_error, get_attribute_variants

_logger = logging.getLogger("g2p-register-domain-service")


class G2PRegisterDomainServiceSowing(G2PRegisterDomainService):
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
            # Clustered needs Land ID (cluster), Independent needs Land ID; both ticked
            # needs both. No Cluster status (ODK, file import): Land ID, as before.
            from .cropsown_intake_validation_service import cluster_sides
            clustered, independent = cluster_sides(record)
            if clustered and not str(record.get("cluster_land_id") or "").strip():
                validation_error("Land ID (cluster) is required in Sowing details.")
            if (independent or not clustered) and not str(record.get("land_id") or "").strip():
                validation_error("Land ID is required in Sowing details.")
            from .domain_validation_utils import resolve_production_season
            prod_season = await resolve_production_season(record, session)
            if prod_season and not record.get("production_season"):
                record["production_season"] = prod_season

            season = record.get("season") or record.get("cluster_season")
            if prod_season and season:
                p_clean = str(prod_season).replace("CROP_SEASON_", "").strip().upper()
                s_clean = str(season).replace("CROP_SEASON_", "").strip().upper()
                if p_clean != s_clean:
                    validation_error(
                        f"Season '{season}' in Sowing details does not match the Production season '{prod_season}' specified in Farmer identity."
                    )


            self._validate_sowing_date(record)
            self._validate_area_sown(record)
            # Same row: Total land area shows only when "Is planning record created?" is No;
            # a Clustered row always shows Total cultivated area.
            from .domain_validation_utils import as_bool, validate_not_more_than
            if as_bool(record.get("is_land_recorded")) is not True:
                validate_not_more_than(record, "area_sown", "land_area",
                                       "Area sown ({value} hectares) cannot be more than Total land area ({limit} hectares).")
            validate_not_more_than(record, "cluster_area_sown", "cluster_area_hectare",
                                   "Area sown, cluster ({value} hectares) cannot be more than Total cultivated area ({limit} hectares).")
            # Same row: Area sown, cluster needs Total cultivated area.
            from .domain_validation_utils import is_blank
            if clustered and not is_blank(record.get("cluster_area_sown")) and is_blank(record.get("cluster_area_hectare")):
                validation_error("Enter Total cultivated area first: Area sown, cluster needs Total cultivated area.")
            from .domain_compute_utils import is_date_in_season
            if session:
                # Retired check (Sowing / Harvest may create a Crop Sown record): see _validate_existing_crop_sown_record_required.
                # await self._validate_existing_crop_sown_record_required(record, session=session)
                # await self._validate_land_id_matches_planning(record, session=session)  # Land ID match not used in the current workflow
                await self._validate_sowing_after_cultivation(record, session=session)
                await self._validate_date_in_season_enhanced(record, "sowing_date", session=session)
            # Area sown is checked only against Total land area (Total cultivated area for a
            # Clustered row): the row's own, above, or with a Yes the land's, below. It is not
            # compared with the crop areas of Planning or Cultivation.
            from .domain_validation_utils import run_record_cross_validation
            # "Is planning record created?" Yes: the Land ID is in Planning or Cultivation
            # (Clustered: Cluster or Cultivation cluster) of this farmer, year and season, and
            # Area sown is not more than that land's total area (Cultivation first).
            from .cropsown_intake_validation_service import validate_land_recorded
            await run_record_cross_validation(validate_land_recorded, record, session)
            # The map can hand back numbers; the columns hold text.
            for key in ("latitude", "longitude", "cluster_latitude", "cluster_longitude"):
                if isinstance(record.get(key), (int, float)) and not isinstance(record.get(key), bool):
                    record[key] = str(record[key])
        self._validate_no_duplicate_commodity_season(active_records)
        # The crops sown on one Land ID together: not more than its Total land area.
        from .domain_validation_utils import run_rows_cross_validation
        from .cropsown_intake_validation_service import validate_area_sown_per_land
        await run_rows_cross_validation(validate_area_sown_per_land, active_records, session)
        # One Land ID, one location: within these rows, then against the intake's other
        # sections and the farmer's registered crop records.
        from .land_location import section_check, validate_rows_one_location
        validate_rows_one_location(active_records)
        from .domain_validation_utils import run_previous_section_validation
        await run_previous_section_validation(section_check("sowings"), active_records, session)
        # Cross-section (on Next): Sowing date >= matching Cultivation / Cultivation Cluster date.
        from .domain_validation_utils import run_previous_section_validation
        from .cropsown_intake_validation_service import validate_sowing_against_cultivation
        await run_previous_section_validation(validate_sowing_against_cultivation, active_records, session)

    def _validate_no_duplicate_commodity_season(self, records: list[dict]) -> None:
        seen: set[tuple[str, str, str, str]] = set()
        for record in records:
            commodity = str(
                record.get("commodity")
                or record.get("cluster_name")
                or record.get("cluster_id")
                or ""
            ).strip()
            season = str(
                record.get("season")
                or record.get("cluster_season")
                or record.get("production_season")
                or ""
            ).strip()
            land_id = str(record.get("land_id") or "").strip()
            cluster_land_id = str(record.get("cluster_land_id") or "").strip()
            if not commodity and not land_id and not cluster_land_id:
                continue
            key = (commodity, season, land_id, cluster_land_id)
            if key in seen:
                if record.get("commodity"):
                    validation_error(
                        "Duplicate commodity entries for the same season and land are not allowed"
                    )
                else:
                    validation_error(
                        "Duplicate sowing entries for the same season and land are not allowed"
                    )
            seen.add(key)

    # Retired: Sowing / Harvest may create a Crop Sown record (parent reuse attaches it to an
    # existing one when the four keys match). This check never ran in practice (saved rows
    # carry no Fayda ID or submission_id), so it is commented out rather than kept as a rule.
    # async def _validate_existing_crop_sown_record_required(self, record: dict, session) -> None:
    #     fayda_fan_id = record.get("fayda_fan_id") or record.get("fayda_id")
    #     crop_year = record.get("crop_year")
    #     prod_season = record.get("production_season")
    #     submission_id = record.get("submission_id")

    #     if session and submission_id:
    #         if not fayda_fan_id or not crop_year or not prod_season:
    #             from sqlalchemy import text
    #             res_hdr = await session.execute(
    #                 text("SELECT fayda_fan_id, crop_year, production_season FROM g2p_intake_form_crop_sowns WHERE submission_id = :sub_id"),
    #                 {"sub_id": submission_id}
    #             )
    #             row_hdr = res_hdr.fetchone()
    #             if row_hdr:
    #                 fayda_fan_id = fayda_fan_id or row_hdr[0]
    #                 crop_year = crop_year or row_hdr[1]
    #                 prod_season = prod_season or row_hdr[2]

    #     if not fayda_fan_id:
    #         return

    #     from sqlalchemy import text
    #     query = (
    #         "SELECT internal_record_id::text, crop_year, production_season "
    #         "FROM g2p_register_crop_sowns "
    #         "WHERE fayda_fan_id = :fayda AND record_status = 'ACTIVE'"
    #     )
    #     params = {"fayda": str(fayda_fan_id).strip()}
    #     if crop_year:
    #         query += " AND crop_year = :c_year"
    #         params["c_year"] = str(crop_year).strip()

    #     res = await session.execute(text(query), params)
    #     rows = res.fetchall()

    #     matched = False
    #     if prod_season:
    #         p_clean = str(prod_season).replace("CROP_SEASON_", "").strip().upper()
    #         for r in rows:
    #             r_season = r[2]
    #             r_clean = str(r_season or "").replace("CROP_SEASON_", "").strip().upper()
    #             if p_clean == r_clean:
    #                 matched = True
    #                 break
    #     elif len(rows) > 0:
    #         matched = True

    #     if not matched:
    #         year_str = f" in Crop Year '{crop_year}'" if crop_year else ""
    #         season_str = f" and Season '{prod_season}'" if prod_season else ""
    #         validation_error(
    #             f"No existing crop sown record found for Fayda ID '{fayda_fan_id}'{year_str}{season_str}. "
    #             f"Sowing cannot create a new crop sown record. Please ensure a Cultivation/crop sown record already exists for this Farmer identity."
    #         )

    async def _validate_sowing_after_cultivation(self, record: dict, session) -> None:
        sowing_date = parse_date(record.get("sowing_date"))

        land_id = str(record.get("land_id") or "").strip()
        submission_id = record.get("submission_id")
        link_internal_record_id = record.get("link_internal_record_id")
        fayda_fan_id = record.get("fayda_fan_id")

        from sqlalchemy import text

        commodity = record.get("commodity")
        if not commodity or not str(commodity).strip():
            return
        commodity_vars = get_attribute_variants(commodity, "CROP_COMMODITY")

        master_ids = set()
        if submission_id:
            if not fayda_fan_id:
                res_f = await session.execute(
                    text("SELECT fayda_fan_id FROM g2p_intake_form_crop_sowns WHERE submission_id = :sub_id AND fayda_fan_id IS NOT NULL"),
                    {"sub_id": submission_id}
                )
                f_row = res_f.fetchone()
                if f_row and f_row[0]:
                    fayda_fan_id = f_row[0]

            res_root = await session.execute(
                text("SELECT internal_record_id::text FROM g2p_intake_form_crop_sowns WHERE submission_id = :sub_id AND internal_record_id IS NOT NULL"),
                {"sub_id": submission_id}
            )
            row_root = res_root.fetchone()
            if row_root and row_root[0]:
                master_ids.add(str(row_root[0]))

        internal_record_id = record.get("internal_record_id")
        if link_internal_record_id:
            master_ids.add(str(link_internal_record_id))
        elif internal_record_id:
            res_root = await session.execute(
                text("SELECT internal_record_id::text FROM g2p_register_crop_sowns WHERE internal_record_id = :rec_id AND record_status = 'ACTIVE'"),
                {"rec_id": str(internal_record_id)}
            )
            if res_root.fetchone():
                master_ids.add(str(internal_record_id))
            else:
                res_child = await session.execute(
                    text("SELECT link_internal_record_id::text FROM g2p_register_sowings WHERE internal_record_id = :rec_id"),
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

        season = record.get("season") or record.get("cluster_season")
        season_vars = get_attribute_variants(season, "CROP_SEASON") if season else []

        raw_cs = record.get("cluster_status")
        if isinstance(raw_cs, (list, tuple, set)):
            cluster_status = " ".join(str(item) for item in raw_cs if item).upper()
        else:
            cluster_status = str(raw_cs or "").upper()
        if "INDEPENDENT" in cluster_status or "NON_CLUSTER" in cluster_status or "NON-CLUSTER" in cluster_status:
            is_clustered = False
        elif "CLUSTERED" in cluster_status or cluster_status == "CLUSTER" or "CLUSTER_STATUS_CLUSTERED" in cluster_status:
            is_clustered = True
        elif "CLUSTER" in cluster_status:
            is_clustered = True
        else:
            is_clustered = bool(record.get("cluster_name") and not record.get("commodity"))

        prior_date = None
        prior_stage = None
        has_prior_record = False

        if is_clustered:
            if submission_id:
                query = "SELECT start_gc FROM g2p_intake_form_cultivation_clusters WHERE submission_id = :sub_id"
                params = {"sub_id": submission_id}
                if land_id:
                    query += " AND land_id = :land_id"
                    params["land_id"] = land_id
                res = await session.execute(text(query), params)
                row = res.fetchone()
                if row:
                    has_prior_record = True
                    if row[0]:
                        prior_date = parse_date(row[0])
                        prior_stage = "Cultivation Cluster Date"

            if not has_prior_record and master_ids:
                query = "SELECT start_gc FROM g2p_register_cultivation_clusters WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'"
                params = {"m_ids": list(master_ids)}
                if land_id:
                    query += " AND land_id = :land_id"
                    params["land_id"] = land_id
                query += " ORDER BY start_gc DESC"
                res = await session.execute(text(query), params)
                row = res.fetchone()
                if row:
                    has_prior_record = True
                    if row[0]:
                        prior_date = parse_date(row[0])
                        prior_stage = "Cultivation Cluster Date"

            # Not used in the current workflow: an earlier record is not required.
            # The date check below still runs when one is found.
            # if not has_prior_record:
            #     cluster_name = record.get("cluster_name") or ""
            #     c_str = f" for Cluster '{cluster_name}'" if cluster_name else ""
            #     validation_error(
            #         f"No cultivation cluster record found{c_str} on Land ID '{land_id}'. "
            #         f"You cannot create a sowing record for this cluster."
            #     )
        else:
            if submission_id:
                query = "SELECT actual_cultivation_date, commodity FROM g2p_intake_form_cultivations WHERE submission_id = :sub_id"
                params = {"sub_id": submission_id}
                if land_id:
                    query += " AND land_id = :land_id"
                    params["land_id"] = land_id
                res = await session.execute(text(query), params)
                for r in res.fetchall():
                    c_date, c_comm = r[0], r[1]
                    if c_comm and any(v.upper() == str(c_comm).strip().upper() for v in commodity_vars):
                        has_prior_record = True
                        if c_date:
                            prior_date = parse_date(c_date)
                            prior_stage = "Cultivation Date"
                        break

            if not has_prior_record and master_ids:
                query = "SELECT actual_cultivation_date FROM g2p_register_cultivations WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'"
                params = {"m_ids": list(master_ids)}
                if season_vars:
                    query += " AND season = ANY(:season_vars)"
                    params["season_vars"] = season_vars
                if commodity_vars:
                    query += " AND commodity = ANY(:commodity_vars)"
                    params["commodity_vars"] = commodity_vars
                if land_id:
                    query += " AND land_id = :land_id"
                    params["land_id"] = land_id
                query += " ORDER BY actual_cultivation_date DESC"
                res = await session.execute(text(query), params)
                row = res.fetchone()
                if row:
                    has_prior_record = True
                    if row[0]:
                        prior_date = parse_date(row[0])
                        prior_stage = "Cultivation Date"

            # Not used in the current workflow: an earlier record is not required.
            # The date check below still runs when one is found.
            # if not has_prior_record:
            #     crop_name = record.get("commodity") or ""
            #     crop_str = f" for Crop '{crop_name}'" if crop_name else ""
            #     validation_error(
            #         f"No cultivation record found{crop_str} on Land ID '{land_id}'. "
            #         f"A cultivation record is required before a sowing record can be created."
            #     )

        if sowing_date and prior_date and sowing_date < prior_date:
            validation_error(
                f"Sowing date ({ethiopian_date_text(sowing_date)}) cannot be earlier than "
                f"{prior_stage or 'Cultivation date'} ({ethiopian_date_text(prior_date)})."
            )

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
                f"Sowing date ({ethiopian_date_text(value)}) is before Season start date ({ethiopian_date_text(start_gc)})."
            )
        if end_gc and value > end_gc:
            validation_error(
                f"Sowing date ({ethiopian_date_text(value)}) is after Season end date ({ethiopian_date_text(end_gc)})."
            )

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
        fayda_fan_id = record.get("fayda_fan_id")

        from sqlalchemy import text

        if submission_id:
            for tbl in ("g2p_intake_form_cultivations", "g2p_intake_form_plannings"):
                query = f"SELECT start_gc, end_gc FROM {tbl} WHERE submission_id = :sub_id"
                params = {"sub_id": submission_id}
                if land_id:
                    query += " AND land_id = :land_id"
                    params["land_id"] = land_id
                res = await session.execute(text(query), params)
                row = res.fetchone()
                if row and (row[0] or row[1]):
                    return parse_date(row[0]) if row[0] else start, parse_date(row[1]) if row[1] else end

        master_ids = set()
        if link_internal_record_id:
            master_ids.add(str(link_internal_record_id))
        if fayda_fan_id:
            res_m = await session.execute(
                text("SELECT internal_record_id::text FROM g2p_register_crop_sowns WHERE fayda_fan_id = :fayda AND record_status = 'ACTIVE'"),
                {"fayda": fayda_fan_id}
            )
            for r in res_m.fetchall():
                if r[0]:
                    master_ids.add(str(r[0]))

        if master_ids:
            for tbl in ("g2p_register_cultivations", "g2p_register_plannings"):
                query = f"SELECT start_gc, end_gc FROM {tbl} WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'"
                params = {"m_ids": list(master_ids)}
                if land_id:
                    query += " AND land_id = :land_id"
                    params["land_id"] = land_id
                res = await session.execute(text(query), params)
                row = res.fetchone()
                if row and (row[0] or row[1]):
                    return parse_date(row[0]) if row[0] else start, parse_date(row[1]) if row[1] else end

        return start, end

    # Not used in the current workflow: a Land ID does not have to match an earlier
    # section (any stage may start a crop record). Date and area checks stay.
    # Kept commented out for reference.
    # async def _validate_land_id_matches_planning(self, record: dict, session) -> None:
    #     land_id = record.get("land_id")
    #     if not land_id or not str(land_id).strip():
    #         return
    #
    #     submission_id = record.get("submission_id")
    #     link_internal_record_id = record.get("link_internal_record_id")
    #     fayda_fan_id = record.get("fayda_fan_id")
    #
    #     if not submission_id and not link_internal_record_id and not fayda_fan_id:
    #         return
    #
    #     from sqlalchemy import text
    #
    #     valid_land_ids = set()
    #
    #     # 1. Check current submission intake tables for Cultivation and Cultivation Clusters
    #     if submission_id:
    #         for tbl in ["g2p_intake_form_cultivations", "g2p_intake_form_cultivation_clusters"]:
    #             res = await session.execute(
    #                 text(f"SELECT land_id FROM {tbl} WHERE submission_id = :sub_id"),
    #                 {"sub_id": submission_id}
    #             )
    #             for row in res.fetchall():
    #                 if row[0] and str(row[0]).strip():
    #                     valid_land_ids.add(str(row[0]).strip())
    #
    #         if not fayda_fan_id:
    #             res_f = await session.execute(
    #                 text("SELECT fayda_fan_id FROM g2p_intake_form_crop_sowns WHERE submission_id = :sub_id AND fayda_fan_id IS NOT NULL"),
    #                 {"sub_id": submission_id}
    #             )
    #             f_row = res_f.fetchone()
    #             if f_row and f_row[0]:
    #                 fayda_fan_id = f_row[0]
    #
    #     # 2. Check registered DB records by link_internal_record_id or internal_record_id or Fayda ID
    #     master_ids = set()
    #     internal_record_id = record.get("internal_record_id")
    #     if link_internal_record_id:
    #         master_ids.add(str(link_internal_record_id))
    #     elif internal_record_id:
    #         res_root = await session.execute(
    #             text("SELECT internal_record_id::text FROM g2p_register_crop_sowns WHERE internal_record_id = :rec_id AND record_status = 'ACTIVE'"),
    #             {"rec_id": str(internal_record_id)}
    #         )
    #         if res_root.fetchone():
    #             master_ids.add(str(internal_record_id))
    #         else:
    #             res_child = await session.execute(
    #                 text("SELECT link_internal_record_id::text FROM g2p_register_sowings WHERE internal_record_id = :rec_id"),
    #                 {"rec_id": str(internal_record_id)}
    #             )
    #             row_c = res_child.fetchone()
    #             if row_c and row_c[0]:
    #                 master_ids.add(str(row_c[0]))
    #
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
    #
    #     if fayda_fan_id:
    #         query_m = "SELECT internal_record_id::text, crop_year, production_season FROM g2p_register_crop_sowns WHERE fayda_fan_id = :fayda AND record_status = 'ACTIVE'"
    #         params_m = {"fayda": str(fayda_fan_id).strip()}
    #         if crop_year:
    #             query_m += " AND crop_year = :c_year"
    #             params_m["c_year"] = str(crop_year).strip()
    #         res_m = await session.execute(text(query_m), params_m)
    #         for row in res_m.fetchall():
    #             r_id, r_year, r_season = row[0], row[1], row[2]
    #             if prod_season and r_season:
    #                 p_clean = str(prod_season).replace("CROP_SEASON_", "").strip().upper()
    #                 r_clean = str(r_season).replace("CROP_SEASON_", "").strip().upper()
    #                 if p_clean == r_clean:
    #                     master_ids.add(str(r_id))
    #             else:
    #                 master_ids.add(str(r_id))
    #
    #     if master_ids:
    #         for tbl in ["g2p_register_cultivations", "g2p_register_cultivation_clusters"]:
    #             res_db = await session.execute(
    #                 text(f"SELECT land_id FROM {tbl} WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'"),
    #                 {"m_ids": list(master_ids)}
    #             )
    #             for row in res_db.fetchall():
    #                 if row[0] and str(row[0]).strip():
    #                     valid_land_ids.add(str(row[0]).strip())
    #
    #     if str(land_id).strip() not in valid_land_ids:
    #         for tbl in ["g2p_register_cultivations", "g2p_register_cultivation_clusters"]:
    #             res_fallback = await session.execute(
    #                 text(f"SELECT land_id FROM {tbl} WHERE land_id = :land_id AND record_status = 'ACTIVE' LIMIT 1"),
    #                 {"land_id": str(land_id).strip()}
    #             )
    #             if res_fallback.fetchone():
    #                 valid_land_ids.add(str(land_id).strip())
    #                 break
    #
    #     if str(land_id).strip() not in valid_land_ids:
    #         msg_fayda = f" for Fayda ID '{fayda_fan_id}'" if fayda_fan_id else ""
    #         validation_error(f"Land ID '{land_id}' in Sowing does not match any Land ID specified in Cultivation / cultivation cluster{msg_fayda}.")

    def _validate_sowing_date(self, record: dict) -> None:
        # A future sowing date is allowed; field_rules checks it is a real date, on every channel.
        return

    def _validate_area_sown(self, record: dict) -> None:
        area_sown = as_float(record.get("area_sown"))
        if area_sown is not None and area_sown <= 0:
            validation_error("Area sown must be greater than zero")

    def construct_search_text(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing search text for sowing")

        keys = [
            "functional_record_id",
            "land_id",
            "cluster_land_id",
            "season",
            "cluster_season",
            "commodity",
            "crop_variety",
            "crop_category",
            "area_sown",
            "cluster_area_sown",
            "seed_class",
            "fertilizer_type",
            "cultivated_by",
            "cluster_status",
            "cluster_id",
            "cluster_name",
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
        _logger.info("Constructing record name for sowing")

        commodity = payload.get("commodity") or ""
        season = payload.get("season") or payload.get("cluster_season") or ""
        area = payload.get("area_sown") or payload.get("cluster_area_sown") or ""

        record_name = []
        if extra:
            record_name.extend(str(item).strip() for item in extra if str(item).strip())
        for val in (commodity, season, area):
            if str(val).strip():
                record_name.append(str(val).strip())

        return " ".join(record_name).strip()
