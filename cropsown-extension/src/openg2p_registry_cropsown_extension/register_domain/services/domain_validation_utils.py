from contextlib import asynccontextmanager
from datetime import date, datetime

from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException


def validation_error(message: str) -> None:
    raise G2PRegistryException(
        code=G2PRegistryErrorCodes.REQUEST_VALIDATION_ERROR.value[1],
        message=message,
    )


@asynccontextmanager
async def intake_session():
    """A session for a cross-section check that the platform called without one.

    During an intake section save it is the save's own session (CropIntakeService), inside
    a savepoint so a failed read cannot spoil the save: the check then sees what the same
    transaction already wrote, as ODK ingestion needs (it saves the Farmer identity and all
    sections of a submission before committing). Otherwise a session of its own."""
    try:
        from .crop_intake_service import session_ctx

        shared = session_ctx.get()
    except Exception:
        shared = None
    if shared is not None:
        async with shared.begin_nested():
            yield shared
        return
    from openg2p_fastapi_common.context import get_async_session_maker

    async with get_async_session_maker()() as own_session:
        yield own_session


def parse_date(value) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
        except ValueError:
            pass
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue
    return None


def as_int(value) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def as_float(value) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def as_bool(value) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes"}:
            return True
        if normalized in {"false", "0", "no"}:
            return False
    return bool(value)


def is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) == 0
    return False


# Row limits: two fields of the same table row compared on Next, submit, ODK, file import
# and change requests. Blank values are not compared.
def validate_season_window(record: dict) -> None:
    """End date on or after Start date."""
    start, end = parse_date(record.get("start_gc")), parse_date(record.get("end_gc"))
    if start and end and end < start:
        validation_error("End date cannot be earlier than Start date.")


def validate_date_in_window(record: dict, field: str, label: str) -> None:
    """record[field] on or after Start date and on or before End date (each when given)."""
    value = parse_date(record.get(field))
    start, end = parse_date(record.get("start_gc")), parse_date(record.get("end_gc"))
    if value and ((start and value < start) or (end and value > end)):
        validation_error(f"{label} must be between Start date and End date.")


# Irrigation (dry season) is farmed without rain, so Rainfed is not a water source for it
# (Master Data lists CROP_SEASON and WATER_SOURCE). The pack's Rainfed code is "rainfall"; the
# older codes stay for records saved before.
DRY_SEASON = "SEASON_IRRIGATION"
RAINFED = ("RAINFALL", "WS_RAINFED", "RAINFED")


def validate_water_source_for_season(record: dict, prod_season=None) -> None:
    """Water source Rainfed is refused when the row's Season, else the Production season,
    is Irrigation (dry season)."""
    season = str(record.get("season") or prod_season or "").replace("CROP_SEASON_", "").strip().upper()
    water = str(record.get("water_source") or "").strip().upper()
    if season == DRY_SEASON and water in RAINFED:
        validation_error(
            "Water source cannot be Rainfed when the Season is Irrigation (dry season). "
            "Choose the irrigation water source."
        )


def validate_not_more_than(record: dict, field: str, limit_field: str, message: str) -> None:
    """record[field] not more than a positive record[limit_field]; message takes {value} and {limit}."""
    value, limit = as_float(record.get(field)), as_float(record.get(limit_field))
    if value is not None and limit is not None and limit > 0 and value > limit + 1e-6:
        validation_error(message.format(value=f"{value:g}", limit=f"{limit:g}"))


def validate_alphabetical_name(value, field_name: str) -> None:
    if is_blank(value):
        return
    if field_name in {"Farmer name", "Development agent name", "Supervisor name"}:
        from .field_rules import explain, name_issue
        problem=name_issue(value,"farmer_name")
        if problem:
            validation_error(explain(problem).replace("Farmer name",field_name,1))
        return
    import re
    # Non-person botanical/local names retain their separate legacy contract.
    if not re.match(r"^[a-zA-Z0-9\s\.\-_]+$", str(value).strip()):
        validation_error(f"{field_name} can contain only letters, numbers and spaces")


def validate_mobile_number(value, field_name: str) -> None:
    if is_blank(value):
        return
    import re
    # Ethiopian mobile numbers: +251 or 0 prefix, then 7/9, then 8 digits
    # (e.g. +251911234567 or 0911234567).
    if not re.match(r"^(\+251[79]\d{8}|0[79]\d{8})$", str(value).strip()):
        validation_error(
            f"{field_name} must be a valid Ethiopian mobile number "
            f"(e.g. +251911234567 or 0911234567)"
        )


def validate_land_id(value, field_name: str = "Land ID") -> None:
    if is_blank(value):
        return
    if " " in str(value):
        validation_error(f"{field_name} must not contain spaces or gaps (e.g. '12345')")


def get_row_field(row: dict, field_name: str):
    if not isinstance(row, dict):
        return None
    val = row.get(field_name)
    if val is not None and str(val).strip() not in ("", "None", "null", "Select"):
        return val
    for k, v in row.items():
        if isinstance(k, str) and (k.endswith(f".{field_name}") or k == field_name) and v is not None:
            if str(v).strip() not in ("", "None", "null", "Select"):
                return v
    for k, v in row.items():
        if isinstance(v, dict):
            sub_val = v.get(field_name)
            if sub_val is not None and str(sub_val).strip() not in ("", "None", "null", "Select"):
                return sub_val
    return None


def get_attribute_variants(value, prefix: str = "") -> list[str]:
    if not value or not str(value).strip():
        return []
    v_str = str(value).strip()
    clean = v_str
    for p in ("CROP_SEASON_", "CROP_COMMODITY_", "CROP_CATEGORY_"):
        clean = clean.replace(p, "")
    clean = clean.strip().upper()
    variants = {v_str, clean, v_str.upper(), v_str.lower(), clean.capitalize()}
    if prefix:
        variants.add(f"{prefix}_{clean}")
    return [v for v in variants if v]


async def resolve_production_season(record: dict, session) -> str | None:
    """The Production season of the record's Crop record, or None when it cannot be found.

    The sections compare their own Season with it ("Season ... does not match the Production
    season ..."). None means "no season to compare with", and the section then accepts its row.
    That includes a read that fails when the platform supplied no session (below): the season
    check fails open, so a database fault never blocks a save. It is not the only guard: Submit
    refuses a blank or invalid crop year and season (CropIntakeService._season_problem), and a
    saved Crop record keeps its season (_validate_immutability_of_season_and_year). A mismatch
    that was found is always refused. tests/test_season_check_fails_open.py pins both sides.
    The repository docs and CONTRIBUTING do not ask for the check to fail closed; the OpenG2P
    docs were not checked."""
    if not isinstance(record, dict):
        return None

    prod_season = (
        record.get("production_season")
        or record.get("6b06a95a-9a6c-5a33-a33d-c1625716c59c.production_season")
    )
    if prod_season:
        return prod_season

    for k, v in record.items():
        if isinstance(k, str) and k.endswith("production_season") and v:
            return v

    # The platform calls validate_domain_attributes (and thus this) WITHOUT a DB
    # session during the intake "Next" / CR save, and child-section payloads carry
    # no submission/record id. Supply the submission_id from the intake-save
    # ContextVar (set by CropIntakeService) and open our own session, then reuse
    # the DB resolution below.
    if session is None:
        enriched = record
        if not record.get("submission_id"):
            try:
                from .crop_intake_service import submission_ctx

                ctx_submission = submission_ctx.get()
            except Exception:
                ctx_submission = None
            if ctx_submission:
                enriched = {**record, "submission_id": ctx_submission}
        try:
            async with intake_session() as own_session:
                return await resolve_production_season(enriched, own_session)
        except Exception:  # noqa: BLE001 - fails open on purpose, see the docstring
            return None

    submission_id = record.get("submission_id")
    if session and submission_id:
        from sqlalchemy import text
        res_hdr = await session.execute(
            text("SELECT production_season FROM g2p_intake_form_crop_sowns WHERE submission_id = :sub_id AND production_season IS NOT NULL LIMIT 1"),
            {"sub_id": submission_id}
        )
        row_hdr = res_hdr.fetchone()
        if row_hdr and row_hdr[0]:
            return row_hdr[0]

    internal_ids = [
        record.get("link_internal_record_id"),
        record.get("internal_record_id"),
        record.get("record_id"),
        record.get("subject_internal_record_id"),
    ]
    internal_ids = [str(x).strip() for x in internal_ids if x and str(x).strip()]

    if session and internal_ids:
        from sqlalchemy import text
        # 1. Direct check on root g2p_register_crop_sowns
        res_reg = await session.execute(
            text("SELECT production_season FROM g2p_register_crop_sowns WHERE internal_record_id = ANY(:rec_ids) AND production_season IS NOT NULL LIMIT 1"),
            {"rec_ids": internal_ids}
        )
        row_reg = res_reg.fetchone()
        if row_reg and row_reg[0]:
            return row_reg[0]

        # 2. Check child tables to find link_internal_record_id
        child_tables = [
            "g2p_register_plannings",
            "g2p_register_cultivations",
            "g2p_register_cultivation_clusters",
            "g2p_register_clusters",
            "g2p_register_sowings",
            "g2p_register_harvests",
            "g2p_register_productions",
        ]
        for tbl in child_tables:
            res_c = await session.execute(
                text(f"SELECT link_internal_record_id FROM {tbl} WHERE internal_record_id = ANY(:rec_ids) AND link_internal_record_id IS NOT NULL LIMIT 1"),
                {"rec_ids": internal_ids}
            )
            row_c = res_c.fetchone()
            if row_c and row_c[0]:
                res_p = await session.execute(
                    text("SELECT production_season FROM g2p_register_crop_sowns WHERE internal_record_id = :p_id AND production_season IS NOT NULL LIMIT 1"),
                    {"p_id": str(row_c[0])}
                )
                row_p = res_p.fetchone()
                if row_p and row_p[0]:
                    return row_p[0]

        # 3. Check intake child tables to find submission_id
        intake_tables = [
            "g2p_intake_form_plannings",
            "g2p_intake_form_cultivations",
            "g2p_intake_form_cultivation_clusters",
            "g2p_intake_form_clusters",
            "g2p_intake_form_sowings",
            "g2p_intake_form_harvests",
            "g2p_intake_form_productions",
        ]
        for itbl in intake_tables:
            res_i = await session.execute(
                text(f"SELECT submission_id FROM {itbl} WHERE internal_record_id = ANY(:rec_ids) AND submission_id IS NOT NULL LIMIT 1"),
                {"rec_ids": internal_ids}
            )
            row_i = res_i.fetchone()
            if row_i and row_i[0]:
                res_ip = await session.execute(
                    text("SELECT production_season FROM g2p_intake_form_crop_sowns WHERE submission_id = :s_id AND production_season IS NOT NULL LIMIT 1"),
                    {"s_id": str(row_i[0])}
                )
                row_ip = res_ip.fetchone()
                if row_ip and row_ip[0]:
                    return row_ip[0]

    if session:
        fayda_fan_id = record.get("fayda_fan_id") or record.get("fayda_id")
        farmer_id = record.get("farmer_id")
        if fayda_fan_id or farmer_id:
            from sqlalchemy import text
            query = "SELECT production_season FROM g2p_register_crop_sowns WHERE record_status = 'ACTIVE' AND production_season IS NOT NULL"
            params = {}
            if farmer_id:
                query += " AND farmer_id = :farmer_id"
                params["farmer_id"] = str(farmer_id).strip()
            elif fayda_fan_id:
                query += " AND (TRIM(fayda_fan_id) = :fayda_id OR REPLACE(fayda_fan_id, ' ', '') = :fayda_id)"
                params["fayda_id"] = str(fayda_fan_id).strip()
            res_reg2 = await session.execute(text(query), params)
            row_reg2 = res_reg2.fetchone()
            if row_reg2 and row_reg2[0]:
                return row_reg2[0]

    return None


async def run_previous_section_validation(validator, records: list[dict], session) -> None:
    """Bridge the on-"Next" section save to the cross-section date validators.

    On the Next button the platform calls ``validate_domain_attributes`` WITHOUT a
    DB session, and the child payload carries no ``submission_id`` — so the
    cross-section validators (which need both) never run. Resolve ``submission_id``
    (payload first, then the intake-save ContextVar set by ``CropIntakeService``)
    and open our own session when none was supplied. Validation errors propagate
    (to block Next); infrastructure errors are swallowed so plumbing never blocks
    a save.
    """
    rows = [r for r in (records or []) if isinstance(r, dict)]
    submission_id = next((str(r.get("submission_id")) for r in rows if r.get("submission_id")), None)
    if not submission_id:
        try:
            from .crop_intake_service import submission_ctx

            submission_id = submission_ctx.get()
        except Exception:
            submission_id = None
    if not submission_id:
        return
    try:
        if session is not None:
            await validator(session, rows, submission_id)
        else:
            async with intake_session() as own_session:
                await validator(own_session, rows, submission_id)
    except G2PRegistryException:
        raise
    except Exception:
        return


async def run_rows_cross_validation(check, records: list[dict], session) -> None:
    """run_record_cross_validation for a check over all of a section's rows (signature
    ``check(records, session)``): rows without a submission_id get the intake-save one, and
    the check reads through intake_session() when the platform supplies no session (when no
    session can be had, it runs without one). Validation errors propagate; infrastructure
    errors are swallowed."""
    rows = [r for r in (records or []) if isinstance(r, dict)]
    if session is not None:
        await check(rows, session)
        return
    try:
        from .crop_intake_service import submission_ctx

        sid = submission_ctx.get()
    except Exception:
        sid = None
    if sid:
        rows = [r if r.get("submission_id") else {**r, "submission_id": sid} for r in rows]
    started = False
    try:
        async with intake_session() as own_session:
            started = True
            await check(rows, own_session)
    except G2PRegistryException:
        raise
    except Exception:
        if not started:
            await check(rows, None)


async def run_record_cross_validation(check, record: dict, session) -> None:
    """Bridge a per-record section cross-check (signature ``check(record, session)``)
    so it runs on the Next button. When the platform supplies no session, enrich the
    record with submission_id from the intake-save ContextVar and self-open a session.
    These checks match the previous section by land_id + season against the register,
    so they resolve even without submission/link context. Validation errors propagate
    (to block Next); infrastructure errors are swallowed.
    """
    if session is not None:
        await check(record, session)
        return
    enriched = record
    if not record.get("submission_id"):
        try:
            from .crop_intake_service import submission_ctx

            sid = submission_ctx.get()
        except Exception:
            sid = None
        if sid:
            enriched = {**record, "submission_id": sid}
    try:
        async with intake_session() as own_session:
            await check(enriched, own_session)
    except G2PRegistryException:
        raise
    except Exception:
        return


def is_record_deleted(record: dict) -> bool:
    if not isinstance(record, dict):
        return False
    if record.get("_delete") or record.get("is_deleted") or record.get("_deleted") or record.get("deleted"):
        return True
    edit_action = str(record.get("edit_action") or "").strip().upper()
    if edit_action in ("DELETE", "REMOVE", "DELETED", "REMOVED"):
        return True
    action = str(record.get("_action") or record.get("action") or "").strip().upper()
    if action in ("DELETE", "REMOVE", "DELETED", "REMOVED"):
        return True
    status = str(record.get("record_status") or record.get("status") or record.get("_status") or "").strip().upper()
    if status in ("DELETED", "REMOVED", "DELETE", "REMOVE"):
        return True
    return False


FIELD_LABELS = {
    "planned_date": "Planned date",
    "actual_cultivation_date": "Actual cultivation date",
    "cluster_harvest_date": "Cluster harvest date",
    "sowing_date": "Sowing date",
    "number_of_smallholders": "Number of smallholders",
    "expected_yield": "Expected yield",
    "actual_yield": "Actual yield",
    "yield_per_ha": "Yield per hectare",
    "da_mobile_number": "Development agent mobile number",
    "supervisor_mobile_number": "Supervisor mobile number",
}


def field_label(key: str) -> str:
    """The name staff see for a stored field, never its column name."""
    if key in FIELD_LABELS:
        return FIELD_LABELS[key]
    text = " ".join(str(key or "").replace("_", " ").split())
    return text[:1].upper() + text[1:]
