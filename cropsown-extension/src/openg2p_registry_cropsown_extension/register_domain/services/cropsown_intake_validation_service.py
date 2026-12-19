import logging
import re
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import text, select
from openg2p_registry_core.errors import G2PRegistryErrorCodes, G2PRegistryException
from openg2p_registry_core.models import RegisterPurposeEnum
from .calendar_utils import ethiopian_date_text
from .domain_validation_utils import is_record_deleted

_logger = logging.getLogger("cropsown-intake-validation")


def validation_error(message: str) -> None:
    raise G2PRegistryException(
        code=G2PRegistryErrorCodes.REQUEST_VALIDATION_ERROR.value[1],
        message=message,
    )


def clean_season(season_val: str | None) -> str:
    if not season_val:
        return ""
    return str(season_val).replace("CROP_SEASON_", "").strip().upper()


def clean_commodity(comm_val: str | None) -> str:
    if not comm_val:
        return ""
    return str(comm_val).replace("CROP_COMMODITY_", "").strip().upper()


def commodity_matches(comm1: str | None, comm2: str | None) -> bool:
    if not comm1 or not comm2:
        return False
    c1 = clean_commodity(comm1)
    c2 = clean_commodity(comm2)
    if c1 == c2:
        return True
    # In case one is a name and other is code, or prefix variants
    c1_raw = str(comm1).strip().upper()
    c2_raw = str(comm2).strip().upper()
    return c1_raw == c2_raw


def season_matches(season1: str | None, season2: str | None) -> bool:
    if not season1 or not season2:
        return True
    s1 = clean_season(season1)
    s2 = clean_season(season2)
    return s1 == s2


def parse_date_flexible(val) -> date | None:
    if not val:
        return None
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    if isinstance(val, datetime):
        return val.date()

    val_str = str(val).strip()
    if not val_str:
        return None

    # Handle ISO formats
    if "T" in val_str:
        val_str = val_str.split("T")[0]

    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(val_str, fmt).date()
        except ValueError:
            pass

    match_slash = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", val_str)
    if match_slash:
        try:
            return date(int(match_slash.group(3)), int(match_slash.group(2)), int(match_slash.group(1)))
        except ValueError:
            pass

    match_dash = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", val_str)
    if match_dash:
        try:
            return date(int(match_dash.group(1)), int(match_dash.group(2)), int(match_dash.group(3)))
        except ValueError:
            pass

    return None


def is_clustered_row(row: dict) -> bool:
    cs = row.get("cluster_status")
    if isinstance(cs, (list, tuple, set)):
        items = []
        for x in cs:
            if isinstance(x, dict):
                items.append(str(x.get("value") or x.get("label") or ""))
            else:
                items.append(str(x))
        cs_str = " ".join(items).upper()
    elif isinstance(cs, dict):
        cs_str = str(cs.get("value") or cs.get("label") or "").upper()
    else:
        cs_str = str(cs or "").upper()

    if "INDEPENDENT" in cs_str or "NON_CLUSTER" in cs_str or "NON-CLUSTER" in cs_str:
        return False
    if "CLUSTERED" in cs_str or "CLUSTER_STATUS_CLUSTERED" in cs_str or cs_str == "CLUSTER":
        return True
    if "CLUSTER" in cs_str:
        return True
    if row.get("cluster_name") and not row.get("commodity") and not row.get("crop_type_affected"):
        return True
    return False


def cluster_sides(row: dict) -> tuple[bool, bool]:
    """(Clustered ticked, Independent ticked) in a row's Cluster status."""
    cs = row.get("cluster_status")
    items = cs if isinstance(cs, (list, tuple, set)) else ([cs] if cs else [])
    names = [str((x.get("value") or x.get("label")) if isinstance(x, dict) else x or "").upper() for x in items]
    independent = any("INDEPENDENT" in n or "NON_CLUSTER" in n or "NON-CLUSTER" in n for n in names)
    cluster = any("CLUSTER" in n and "NON_CLUSTER" not in n and "NON-CLUSTER" not in n for n in names)
    return cluster, independent


def row_lands(row: dict) -> tuple[str, str]:
    """(cluster land, independent land) of a Sowing / Harvest row; "" where not ticked.

    Clustered uses Land ID (cluster) (cluster_land_id), Independent uses Land ID
    (land_id); a row with both ticked has both. A row without a Cluster status
    (ODK, file import, older rows) keeps its one Land ID on the side is_clustered_row picks.
    """
    cluster, independent = cluster_sides(row)
    land_id = str(row.get("land_id") or "").strip()
    cluster_land_id = str(row.get("cluster_land_id") or "").strip()
    if not independent and not cluster:
        return (cluster_land_id or land_id, "") if is_clustered_row(row) else ("", land_id)
    return (cluster_land_id if cluster else "", land_id if independent else "")


# Not used: nothing calls get_form_type. It was written for
# validate_farmer_identity_prerequisite, which is not called either. Kept
# commented out for reference.
#
# async def get_form_type(form_id: str | None, session) -> str:
#     """
#     Returns 'planning', 'cultivation', 'sowing', 'harvesting', or 'other'.
#     """
#     if not form_id:
#         return "other"
#     if form_id == "5bf0068c-ce19-46f8-874c-7147997f793b":
#         return "planning"
#     if form_id == "6be15ab9-0f1b-4c38-995f-395d52a1b17a":
#         return "cultivation"
#     if form_id == "4a7c2c98-0ffb-41d8-8fea-f22349823675":
#         return "sowing"
#     if form_id == "52150a37-153d-496d-9cd9-2a3815d6e13b":
#         return "harvesting"
#
#     try:
#         res = await session.execute(
#             text("SELECT form_mnemonic FROM g2p_intake_form_definitions WHERE form_id = :fid"),
#             {"fid": form_id}
#         )
#         row = res.fetchone()
#         if row and row[0]:
#             mnemonic = str(row[0]).lower()
#             if "planning" in mnemonic:
#                 return "planning"
#             if "cultivation" in mnemonic:
#                 return "cultivation"
#             if "sowing" in mnemonic:
#                 return "sowing"
#             if "harvest" in mnemonic:
#                 return "harvesting"
#     except Exception as e:
#         _logger.warning("Error checking form type: %s", e)
#     return "other"


# "Is planning record created?" on Sowing and Harvest rows: the answer's key, the Land ID
# it is about, the earlier sections that may hold that land (Cultivation first), what they
# are called, the earlier section's total area column, the row's own total area column (a
# Clustered Sowing row keeps its Total cultivated area; it may not be more than the earlier
# one either), the row's areas that may not exceed the total, and the total's name.
LAND_RECORDED = (
    ("is_land_recorded", "land_id", "Land ID", ("cultivations", "plannings"),
     "planning or cultivation record", "land_area", None,
     (("area_sown", "Area sown"), ("area_harvested", "Area harvested")), "Total land area"),
    ("is_cluster_land_recorded", "cluster_land_id", "Land ID (cluster)", ("cultivation_clusters", "clusters"),
     "cluster planning or cultivation cluster record", "cluster_area_hectare", "cluster_area_hectare",
     (("cluster_area_sown", "Area sown, cluster"), ("cluster_area_harvested", "Area harvested, cluster")),
     "Total cultivated area"),
)
SECTION_NAMES = {"sowings": "Sowing", "cultivations": "Cultivation", "plannings": "Planning",
                 "cultivation_clusters": "Cultivation cluster", "clusters": "Planning cluster"}


async def recorded_land_total(record: dict, spec: tuple, session) -> tuple[float | None, str] | None:
    """The earlier land of a Yes to "Is planning record created?" (one LAND_RECORDED entry):
    (its total area or None, the section it came from). None when the answer is not Yes,
    there is no Land ID, or neither the intake nor the crop record can be told. Refuses a
    Land ID that is in no earlier section of this farmer, crop year and season."""
    answer_key, land_key, land_label, tables, what, total_column = spec[:6]
    answer = record.get(answer_key)
    if not (answer is True or str(answer).strip().lower() in ("true", "yes")):
        return None
    land_id = str(record.get(land_key) or "").strip()
    if not land_id:
        return None
    found, told = await _find_land_total(record, session, tables, total_column, land_id)
    if not told:
        return None
    if not found:
        validation_error(
            f"No {what} found for {land_label} '{land_id}' for this farmer in this crop year and season. "
            "Check the Land ID, or choose No for \"Is planning record created?\" and enter the land details."
        )
    return found


async def _find_land_total(record: dict, session, tables, total_column, land_id: str) -> tuple[tuple | None, bool]:
    """(the land's earlier row as _earlier_land gives it, False when neither the intake nor a
    crop record can be told): this intake's rows, else the farmer's registered ones."""
    submission_id = record.get("submission_id")
    record_ids: list[str] = []
    found = None  # (total area or None, the section it came from)
    if submission_id:
        found = await _earlier_land(session, tables, total_column, "g2p_intake_form_",
                                    "submission_id = :sid", {"sid": str(submission_id), "land": land_id})
        if not found or found[0] is None:
            record_ids, _, _, _ = await get_master_records_for_submission(session, str(submission_id))
    if record.get("link_internal_record_id"):
        record_ids = [*record_ids, str(record["link_internal_record_id"])]
    if not found and not submission_id and not record_ids:
        return None, False
    if (not found or found[0] is None) and record_ids:
        # Not in this intake, or there without a total area: the farmer's crop records.
        registered = await _earlier_land(session, tables, total_column, "g2p_register_",
                                         "link_internal_record_id = ANY(:ids) AND record_status = 'ACTIVE'",
                                         {"ids": record_ids, "land": land_id}, newest_first=True)
        if registered and (not found or registered[0] is not None):
            found = registered
    return found, True


async def _with_crop_record(record: dict, session, own: str) -> dict:
    """A change request may name only the row it edits, in the `own` section: that row's crop record."""
    if record.get("submission_id") or record.get("link_internal_record_id") or not record.get("internal_record_id"):
        return record
    parent = (await session.execute(
        text(f"SELECT link_internal_record_id FROM g2p_register_{own} WHERE internal_record_id = :id"),
        {"id": str(record["internal_record_id"])})).first()
    return {**record, "link_internal_record_id": parent[0] if parent else None}


async def validate_land_total_unchanged(record: dict, session, own: str, earlier: tuple[str, ...]) -> None:
    """A row's Total land area is that of the same Land ID in an earlier stage (`earlier`, nearest
    first) of this farmer, crop year and season: a plot keeps its size whatever is grown on it.
    A land no earlier stage holds with a total area takes the row's own. The Clustered side of a
    row is not compared. A change request may name only the row it edits, in the `own` section."""
    from .domain_validation_utils import as_float
    from .plain_text import area_text

    _, land_id = row_lands(record)
    area = as_float(record.get("land_area"))
    if session is None or not land_id or area is None or area <= 0:
        return
    record = await _with_crop_record(record, session, own)
    found, _ = await _find_land_total(record, session, earlier, "land_area", land_id)
    if found and found[0] is not None and abs(area - found[0]) > 1e-6:
        validation_error(
            f"Total land area ({area_text(area)} hectares) for Land ID '{land_id}' is not the Total land area "
            f"({area_text(found[0])} hectares) in {SECTION_NAMES[found[1]]}. A plot's Total land area stays the "
            "same from stage to stage: correct it or the Land ID."
        )


async def validate_land_recorded(record: dict, session) -> None:
    """Yes to "Is planning record created?": the Land ID is in an earlier section of the
    same farmer, crop year and season (this intake's rows, else the farmer's matching crop
    records, or the crop record being edited). When neither the intake nor the record
    can be told, nothing is refused.

    The land's total area is then taken from that earlier row, Cultivation first, else
    Planning (Clustered: Cultivation cluster, else Planning cluster). The row's Area sown
    or Area harvested may not be more than it, and neither may a Clustered Sowing row's own
    Total cultivated area. The land is matched by Land ID only, not crop: the plot's size
    does not depend on what is grown on it."""
    if session is None:
        return
    from .domain_validation_utils import as_float

    for spec in LAND_RECORDED:
        land_key, land_label, row_total, areas, total_label = spec[1], spec[2], spec[6], spec[7], spec[8]
        found = await recorded_land_total(record, spec, session)
        if not found:
            continue
        total, section = found
        if total is None or total <= 0:
            continue
        land_id = str(record.get(land_key) or "").strip()
        earlier = f"in {SECTION_NAMES[section]} for {land_label} '{land_id}'"
        own_total = as_float(record.get(row_total)) if row_total else None
        if own_total is not None and own_total > total + 1e-6:
            validation_error(
                f"{total_label} ({own_total:g} hectares) cannot be more than the {total_label} "
                f"({total:g} hectares) {earlier}."
            )
        for area_key, area_label in areas:
            value = as_float(record.get(area_key))
            if value is not None and value > total + 1e-6:
                validation_error(
                    f"{area_label} ({value:g} hectares) cannot be more than {total_label} ({total:g} hectares) "
                    f"{earlier}."
                )


async def _land_rows(record: dict, session, section: str, columns: str, land_id: str | None = None,
                     every_source: bool = False) -> list:
    """`columns` of the rows of an earlier section (`cultivations`, `plannings`) with this record's
    Land ID (or the given `land_id`): this intake's rows, else the farmer's registered ones.
    Empty when there are none. `every_source` gives both together."""
    land_id = str(record.get("land_id") or "" if land_id is None else land_id).strip()
    if not land_id:
        return []
    submission_id = record.get("submission_id")
    record_ids = [str(record["link_internal_record_id"])] if record.get("link_internal_record_id") else []
    sources = []
    if submission_id:
        sources.append(("g2p_intake_form_", "submission_id = :key", {"key": str(submission_id)}))
        record_ids = [*(await get_master_records_for_submission(session, str(submission_id)))[0], *record_ids]
    if record_ids:
        sources.append(("g2p_register_", "link_internal_record_id = ANY(:key) AND record_status = 'ACTIVE'",
                        {"key": record_ids}))
    found = []
    for prefix, where, params in sources:
        rows = (await session.execute(
            text(f"SELECT {columns} FROM {prefix}{section} WHERE {where} AND TRIM(land_id) = :land"),
            {**params, "land": land_id})).fetchall()
        if rows and not every_source:
            return rows
        found.extend(rows)
    return found


def _crop_name(code) -> str:
    """The crop's label from any code form ("PURSLANE", "CROP_PURSLANE", "purslane", "faba_bean")."""
    from .plain_text import CODE, commodity_label
    key = "CROP_" + str(code or "").strip().upper().removeprefix("CROP_")
    return commodity_label(key) if CODE.match(key) else str(code or "").strip()


async def validate_sown_crop_cultivated(record: dict, session) -> None:
    """The crop sown on a land is one Cultivation recorded for it in this season (this intake's rows
    and the farmer's registered ones). A land with no Cultivation row is not compared. A Clustered
    side is also read from the Cultivation cluster's primary and secondary crops."""
    if session is None:
        return
    crop = str(record.get("commodity") or "").strip()
    if not crop:
        return
    record = await _with_crop_record(record, session, "sowings")
    season = record.get("season") or record.get("cluster_season") or record.get("production_season")
    cluster_land, land = row_lands(record)
    cultivation = (("cultivations", "commodity, season"),)
    clustered = (*cultivation, ("cultivation_clusters", "primary_commodity, secondary_commodity, season"))
    for land_id, land_label, sections in ((land, "Land ID", cultivation),
                                          (cluster_land, "Land ID (cluster)", clustered)):
        crops = []
        for section, columns in sections:
            for *row_crops, row_season in await _land_rows(record, session, section, columns, land_id, True):
                if season_matches(season, row_season):
                    crops.extend(str(c).strip() for c in row_crops if c and str(c).strip())
        if crops and not any(commodity_matches(crop, c) for c in crops):
            recorded = ", ".join(sorted({_crop_name(c) for c in crops}))
            validation_error(
                f"Crop '{_crop_name(crop)}' in Sowing is not recorded for {land_label} '{land_id}' in "
                f"Cultivation. Sow a crop Cultivation recorded for this land ({recorded}), or check the Land ID."
            )


def _largest(areas) -> float | None:
    from .domain_validation_utils import as_float

    known = [area for area in map(as_float, areas) if area is not None and area > 0]
    return max(known) if known else None


async def _area_limit(record: dict, session) -> tuple[float, str, str] | None:
    """(the area Area sown may not pass, its name, its section) for this record's Land ID and crop:
    the Actual crop area of its Cultivation row; with no Cultivation row for that land and crop, the
    Total land area of the Planning row of the same Land ID. None when neither has an area."""
    commodity = record.get("commodity")
    if commodity:
        rows = await _land_rows(record, session, "cultivations", "commodity, actual_crop_area")
        cultivated = _largest(area for crop, area in rows if commodity_matches(crop, commodity))
        if cultivated is not None:
            return cultivated, "Actual crop area", "Cultivation"
    planned = _largest(row[0] for row in await _land_rows(record, session, "plannings", "land_area"))
    return (planned, "Total land area", "Planning") if planned is not None else None


async def validate_area_sown_within_crop_area(record: dict, session) -> None:
    """Area sown may not be more than the Actual crop area of the same Land ID and crop in the
    farmer's Cultivation row. With no Cultivation row for that land and crop it may not be more
    than the Total land area of the Planning row of the same Land ID, whatever "Is planning record
    created?" says. With neither, only the row's own Total land area limits it (checked elsewhere)."""
    if session is None:
        return
    from .domain_validation_utils import as_float
    from .plain_text import area_text

    sown = as_float(record.get("area_sown"))
    if sown is None:
        return
    land = str(record.get("land_id") or "").strip()
    limit = await _area_limit(record, session)
    if limit and sown > limit[0] + 1e-6:
        validation_error(
            f"Area sown ({area_text(sown)} hectares) for {_crop_name(record.get('commodity'))} on Land ID "
            f"'{land}' cannot be more than the {limit[1]} ({area_text(limit[0])} hectares) in {limit[2]}."
        )


async def validate_area_sown_per_land(records: list[dict], session) -> None:
    """Independent and Clustered Sowing rows of one land together:
    - Independent: Area sown across rows of one Land ID and season may not exceed its Total land
      area ("Is planning record created?" No -> row's own Total land area; Yes -> Cultivation,
      else Planning).
    - Clustered: Area sown, cluster across rows of one Land ID (cluster) and season may not exceed
      Cultivation's Actual crop area (when rows carry a crop and Cultivation records one for that
      land and crop) or Total cultivated area (largest typed on the rows, else the earlier
      cluster's when "Is planning record created?" is Yes)."""
    from .domain_validation_utils import as_bool, as_float

    by_land: dict[tuple[str, str], list[dict]] = {}
    for record in records:
        if is_record_deleted(record):
            continue
        _, land_id = row_lands(record)
        if land_id and as_float(record.get("area_sown")) is not None:
            season = clean_season(record.get("season") or record.get("production_season"))
            by_land.setdefault((land_id, season), []).append(record)
    for (land_id, _), rows in by_land.items():
        if len(rows) < 2:
            continue  # one row is checked on its own (same row, or validate_land_recorded)
        sown = sum(as_float(r.get("area_sown")) for r in rows)
        total = next((as_float(r.get("land_area")) for r in rows
                      if as_bool(r.get("is_land_recorded")) is not True
                      and (as_float(r.get("land_area")) or 0) > 0), None)
        where = ""
        if total is None and session is not None:
            for row in rows:
                found = await recorded_land_total(row, LAND_RECORDED[0], session)
                if found and found[0] is not None and found[0] > 0:
                    total, where = found[0], f" in {SECTION_NAMES[found[1]]}"
                    break
        if total is not None and sown > total + 1e-6:
            validation_error(
                f"Total area sown ({sown:g} hectares) across all crops for Land ID '{land_id}' "
                f"cannot be more than Total land area ({total:g} hectares){where}."
            )
    await validate_clustered_area_sown_per_land(records, session)


def _sum_areas(rows: list[dict], field: str) -> Decimal:
    from .domain_validation_utils import as_float

    total = Decimal("0")
    for row in rows:
        value = as_float(row.get(field))
        if value is not None:
            total += Decimal(str(value))
    return total


def _season_text(season: str | None) -> str:
    from .plain_text import season_label

    raw = str(season or "").strip()
    if not raw:
        return ""
    label = season_label(raw)
    if label == raw and raw.isupper() and raw.isalpha():
        return raw.capitalize()
    return label


async def _cultivated_crop_area_for(rows: list[dict], land_id: str, commodity: str, session) -> float | None:
    if session is None or not land_id or not commodity:
        return None
    seen_contexts: set[tuple[str | None, str | None]] = set()
    for row in rows:
        context = (
            str(row["submission_id"]) if row.get("submission_id") else None,
            str(row["link_internal_record_id"]) if row.get("link_internal_record_id") else None,
        )
        if context in seen_contexts:
            continue
        seen_contexts.add(context)
        cult_rows = await _land_rows(row, session, "cultivations", "commodity, actual_crop_area", land_id=land_id)
        cultivated = _largest(area for crop, area in cult_rows if commodity_matches(crop, commodity))
        if cultivated is not None:
            return cultivated
    return None


async def validate_clustered_area_sown_per_land(records: list[dict], session) -> None:
    """Clustered Sowing rows of one Land ID (cluster) and season together: their Area sown,
    cluster may not exceed Cultivation's Actual crop area (when rows carry a crop and Cultivation
    records one for that land and crop) or Total cultivated area (largest typed on the rows, else
    the earlier cluster's when "Is planning record created?" is Yes)."""
    from .domain_validation_utils import as_bool, as_float, is_blank
    from .plain_text import area_text

    by_land_season: dict[tuple[str, str], list[tuple[dict, str]]] = {}
    for record in records:
        if is_record_deleted(record):
            continue
        cluster_land_id, _ = row_lands(record)
        if cluster_land_id and as_float(record.get("cluster_area_sown")) is not None:
            raw_season = record.get("cluster_season") or record.get("season") or record.get("production_season")
            season_key = clean_season(raw_season).removeprefix("SEASON_")
            by_land_season.setdefault((cluster_land_id, season_key), []).append(
                (record, str(raw_season or "").strip())
            )

    for (land_id, _), entries in by_land_season.items():
        rows = [entry[0] for entry in entries]
        season_text = _season_text(next((s for _, s in entries if s), ""))

        by_crop: dict[str, list[dict]] = {}
        for row in rows:
            crop = clean_commodity(row.get("commodity"))
            if crop:
                by_crop.setdefault(crop, []).append(row)
        for crop_rows in by_crop.values():
            raw_crop = crop_rows[0].get("commodity")
            cultivated = await _cultivated_crop_area_for(crop_rows, land_id, str(raw_crop), session)
            if cultivated is None:
                continue
            crop_sown = _sum_areas(crop_rows, "cluster_area_sown")
            if crop_sown > Decimal(str(cultivated)) + Decimal("1e-6"):
                lead = "Total area sown, cluster" if len(crop_rows) > 1 else "Area sown, cluster"
                season_part = f" ({season_text})" if season_text else ""
                validation_error(
                    f"{lead} ({area_text(crop_sown)} hectares) for {_crop_name(raw_crop)}{season_part} "
                    f"on Land ID (cluster) '{land_id}' cannot be more than the Actual crop area "
                    f"({area_text(cultivated)} hectares) in Cultivation."
                )

        if len(rows) < 2:
            continue  # one row's Total cultivated area is checked on its own (same row, or validate_land_recorded)

        sown = _sum_areas(rows, "cluster_area_sown")
        total = _largest(row.get("cluster_area_hectare") for row in rows)
        where = ""
        needs_recorded = total is None or any(
            as_bool(r.get("is_cluster_land_recorded")) is True and is_blank(r.get("cluster_area_hectare"))
            for r in rows
        )
        if needs_recorded and session is not None:
            for row in rows:
                found = await recorded_land_total(row, LAND_RECORDED[1], session)
                if found and found[0] is not None and found[0] > 0:
                    if total is None or found[0] < total:
                        total, where = found[0], f" in {SECTION_NAMES[found[1]]}"
                    break
        if total is not None and sown > Decimal(str(total)) + Decimal("1e-6"):
            crops = sorted({_crop_name(r.get("commodity")) for r in rows
                            if r.get("commodity") and str(r.get("commodity")).strip()})
            if len(crops) == 1 and season_text:
                scope = f" for {crops[0]} ({season_text})"
            elif len(crops) == 1:
                scope = f" for {crops[0]}"
            elif season_text:
                scope = f" for {season_text}"
            else:
                scope = ""
            validation_error(
                f"Total area sown, cluster ({area_text(sown)} hectares){scope} "
                f"on Land ID (cluster) '{land_id}' cannot be more than "
                f"Total cultivated area ({area_text(total)} hectares){where}."
            )


async def _earlier_land(session, tables, total_column, prefix, where, params, newest_first=False):
    """The land's earlier rows, `tables` in order (Cultivation first): (total area, table) of the
    first one with a total area; when none has one, (None, the first table that has the land).
    Among a table's rows with an area, registered ones (`newest_first`) give the most recently
    approved; rows approved together, and this intake's rows, give the largest area. None when no
    table has the land."""
    order = (f"COALESCE({total_column}, 0) > 0 DESC" + (", last_approved_at DESC" if newest_first else "")
             + f", {total_column} DESC")
    first_with_land = None
    for table in tables:
        row = (await session.execute(
            text(f"SELECT {total_column} FROM {prefix}{table} WHERE {where} AND TRIM(land_id) = :land "
                 f"ORDER BY {order} LIMIT 1"),
            params)).first()
        if not row:
            continue
        try:
            total = float(row[0]) if row[0] is not None else None
        except (TypeError, ValueError):
            total = None
        if total is not None and total > 0:
            return total, table
        first_with_land = first_with_land or (None, table)
    return first_with_land


async def get_master_records_for_submission(session, submission_id: str | None) -> tuple[list[str], str, str, str]:
    """
    Returns (matched_master_ids, fayda_id, crop_year, prod_season).
    """
    if not submission_id:
        return [], "", "", ""

    res_hdr = await session.execute(
        # The farmer's FAN (16 digits) or, without one, FIN (12 digits).
        text("SELECT COALESCE(NULLIF(TRIM(fayda_fan_id), ''), NULLIF(TRIM(fayda_fin), '')), crop_year, production_season, farmer_id "
             "FROM g2p_intake_form_crop_sowns WHERE submission_id = :sid "
             "AND COALESCE(NULLIF(TRIM(fayda_fan_id), ''), NULLIF(TRIM(fayda_fin), '')) IS NOT NULL LIMIT 1"),
        {"sid": submission_id}
    )
    hdr_row = res_hdr.fetchone()
    if not hdr_row or not hdr_row[0]:
        return [], "", "", ""

    fayda = str(hdr_row[0]).strip()
    fayda_nospaces = fayda.replace(" ", "")
    crop_year = str(hdr_row[1] or "").strip()
    prod_season = str(hdr_row[2] or "").strip()
    farmer_id = str(hdr_row[3] or "").strip()
    season_clean = clean_season(prod_season)

    # Parent key = 4 values (Farmer ID + Fayda ID + Crop Year + Production Season).
    # A record is the same parent only when ALL four match; any one mismatch means
    # a different parent (so a new one may be created downstream).
    query_master = text("""
        SELECT internal_record_id, crop_year, production_season, farmer_id
        FROM g2p_register_crop_sowns
        WHERE (REPLACE(COALESCE(fayda_fan_id, ''), ' ', '') = :fayda_nospaces
               OR REPLACE(COALESCE(fayda_fin, ''), ' ', '') = :fayda_nospaces)
          AND record_status = 'ACTIVE'
    """)
    res_m = await session.execute(query_master, {"fayda": fayda, "fayda_nospaces": fayda_nospaces})
    master_rows = res_m.fetchall()

    matched_master_ids = []
    for r_id, r_year, r_season, r_farmer in master_rows:
        farmer_matches = not farmer_id or str(r_farmer or "").strip() == farmer_id
        year_matches = not crop_year or str(r_year or "").strip() == crop_year
        season_matches = not season_clean or clean_season(r_season) == season_clean
        if farmer_matches and year_matches and season_matches:
            matched_master_ids.append(str(r_id))

    return matched_master_ids, fayda, crop_year, prod_season


_FARMER_ID_PATTERN = re.compile(r"^FR-[0-9]{10}$")


# Not used: nothing calls validate_farmer_identity_required_fields. Its rules are
# handled by the section required-field settings and the crop sown service checks
# (and Fayda FAN ID is optional on the current forms). Kept commented out for reference.
#
# def validate_farmer_identity_required_fields(section_id: str, section_payload: list[dict]):
#     if section_id not in (
#         "cropsown_intake_record_section_01",
#         "cropsown_common_intake_record_section_01",
#         "cropsown_cropsown_record_section_01",
#     ):
#         return
#
#     from .domain_validation_utils import get_row_field, validate_alphabetical_name, as_int
#
#     active_rows = [r for r in (section_payload or []) if isinstance(r, dict) and not is_record_deleted(r)]
#     is_common_intake = (section_id == "cropsown_common_intake_record_section_01")
#
#     if not active_rows:
#         if is_common_intake:
#             validation_error("Fayda ID (FAN) is required in Farmer Identity.")
#         else:
#             validation_error("Farmer ID is required in Farmer Identity.")
#
#     for row in active_rows:
#         farmer_id = get_row_field(row, "farmer_id")
#         fayda_fan_id = get_row_field(row, "fayda_fan_id") or get_row_field(row, "fayda_id")
#         prod_season = get_row_field(row, "production_season") or get_row_field(row, "season")
#
#         # 1. Farmer ID
#         if not is_common_intake:
#             if not farmer_id:
#                 validation_error("Farmer ID is required in Farmer Identity.")
#             if not _FARMER_ID_PATTERN.match(str(farmer_id).strip()):
#                 validation_error(f"Farmer ID must be FR- followed by 10 digits (got '{farmer_id}')")
#
#         # 2. Fayda ID (FAN)
#         if not fayda_fan_id:
#             validation_error("Fayda ID (FAN) is required in Farmer Identity.")
#         fyda_pattern = r"^\d{4} \d{4} \d{4} \d{4}$"
#         if not re.match(fyda_pattern, str(fayda_fan_id).strip()):
#             validation_error(
#                 "Fayda ID must be 16 digits formatted as 4 groups of 4 digits (e.g. 1234 5678 9000 3456) with no letters, special characters, or extra spaces within groups"
#             )
#
#         # 4. Production Season
#         if not prod_season:
#             validation_error("Production Season is required in Farmer Identity.")
#
#         # 5. Farmer Name (optional)
#         farmer_name = get_row_field(row, "farmer_name")
#         if farmer_name:
#             validate_alphabetical_name(farmer_name, "Farmer Name")


# Not used: nothing calls validate_farmer_identity_prerequisite. Its rule (Sowing and
# Harvesting may not create a crop sown record) was replaced by parent reuse, which
# lets any stage create one. Kept commented out for reference.
#
# async def validate_farmer_identity_prerequisite(session, section_payload: list[dict], submission_id: str | None, form_type: str):
#     """
#     Rule: Sowing and Harvesting are NOT allowed to create a new master Crop Sown record.
#     When filling Farmer Identity and clicking 'Next' on Sowing or Harvesting forms,
#     check whether there is already an ACTIVE record for this Fayda ID, Crop Year, and Season
#     in entire Crop Sown records. If none exists, raise an error preventing the user from proceeding.
#     """
#     for row in section_payload or []:
#         if is_record_deleted(row):
#             continue
#         fayda = str(row.get("fayda_fan_id") or row.get("fayda_id") or "").strip()
#         crop_year = str(row.get("crop_year") or "").strip()
#         prod_season = str(row.get("production_season") or "").strip()
#
#         if not fayda:
#             continue
#
#         fayda_nospaces = fayda.replace(" ", "")
#         season_clean = clean_season(prod_season)
#
#         query = text("""
#             SELECT internal_record_id, crop_year, production_season
#             FROM g2p_register_crop_sowns
#             WHERE (TRIM(fayda_fan_id) = :fayda OR REPLACE(fayda_fan_id, ' ', '') = :fayda_nospaces)
#               AND record_status = 'ACTIVE'
#         """)
#         res = await session.execute(query, {"fayda": fayda, "fayda_nospaces": fayda_nospaces})
#         rows = res.fetchall()
#
#         matched = False
#         for r_id, r_year, r_season in rows:
#             year_matches = not crop_year or str(r_year or "").strip() == crop_year
#             season_matches = not season_clean or clean_season(r_season) == season_clean
#             if year_matches and season_matches:
#                 matched = True
#                 break
#
#         if not matched:
#             year_str = f", Crop Year '{crop_year}'" if crop_year else ""
#             season_str = f", Production Season '{prod_season}'" if prod_season else ""
#             stage_name = form_type.capitalize()
#             prereq_msg = (
#                 "Please ensure a Sowing record exists before creating a Harvesting record."
#                 if form_type == "harvesting"
#                 else "Please ensure a Planning / Cultivation record exists before creating a Sowing record."
#             )
#             validation_error(
#                 f"No active Crop Sown record found under Fayda ID '{fayda}'{year_str}{season_str}. "
#                 f"A {stage_name} intake form can only be created for an existing Crop Sown record. "
#                 f"{prereq_msg}"
#             )


# Not used: nothing calls validate_farmer_identity_season_change. A season that does not
# match the other sections is refused by each section's own season check on save and
# again when the intake is checked for approval. Kept commented out for reference.
#
# async def validate_farmer_identity_season_change(session, section_payload: list[dict], submission_id: str | None):
#     if not submission_id or not section_payload:
#         return
#     for row in section_payload:
#         if is_record_deleted(row):
#             continue
#         new_prod_season = (
#             row.get("production_season")
#             or row.get("6b06a95a-9a6c-5a33-a33d-c1625716c59c.production_season")
#             or row.get("season")
#         )
#         if not new_prod_season:
#             continue
#         new_clean = clean_season(new_prod_season)
#         if not new_clean:
#             continue
#
#         intake_tables = [
#             ("g2p_intake_form_plannings", "season", "Crop Planning Details"),
#             ("g2p_intake_form_cultivations", "season", "Cultivation Details"),
#             ("g2p_intake_form_cultivation_clusters", "season", "Cultivation Cluster Details"),
#             ("g2p_intake_form_clusters", "season", "Cluster Information Details"),
#             ("g2p_intake_form_sowings", "COALESCE(season, cluster_season)", "Sowing Details"),
#             ("g2p_intake_form_productions", "season", "Production Details"),
#         ]
#         for tbl, col, sec_label in intake_tables:
#             res = await session.execute(
#                 text(f"SELECT {col} FROM {tbl} WHERE submission_id = :sid AND {col} IS NOT NULL LIMIT 1"),
#                 {"sid": submission_id}
#             )
#             row_c = res.fetchone()
#             if row_c and row_c[0]:
#                 c_clean = clean_season(row_c[0])
#                 if c_clean and c_clean != new_clean:
#                     validation_error(
#                         f"Production Season '{new_prod_season}' does not match Season '{row_c[0]}' in {sec_label} for this submission."
#                     )


# Not used: nothing calls validate_section_season_matches_production_season. The same
# rule (a section's season must match the production season) is in each of the 7
# section services and runs on every save. Kept commented out for reference.
#
# async def validate_section_season_matches_production_season(session, section_id: str, section_payload: list[dict], submission_id: str | None):
#     if not submission_id or not section_payload:
#         return
#     master_ids, fayda, crop_year, prod_season = await get_master_records_for_submission(session, submission_id)
#     if not prod_season and submission_id:
#         res = await session.execute(
#             text("SELECT production_season FROM g2p_intake_form_crop_sowns WHERE submission_id = :sid AND production_season IS NOT NULL LIMIT 1"),
#             {"sid": submission_id}
#         )
#         row = res.fetchone()
#         if row and row[0]:
#             prod_season = row[0]
#
#     if not prod_season:
#         return
#
#     prod_clean = clean_season(prod_season)
#     if not prod_clean:
#         return
#
#     section_names = {
#         "cropsown_planning_details_section_01": "Crop Planning Details",
#         "cropsown_cluster_details_section_01": "Cluster Information Details",
#         "cropsown_cultivation_details_section_01": "Cultivation / Land Preparation Details",
#         "cropsown_cultivation_cluster_details_section_01": "Cultivation Cluster Details",
#         "cropsown_sowing_details_section_01": "Sowing Details",
#         "cropsown_harvest_details_section_01": "Harvest Details",
#         "cropsown_production_details_section_01": "Production Details",
#     }
#     sec_name = section_names.get(section_id, "this section")
#
#     for row in section_payload or []:
#         if is_record_deleted(row):
#             continue
#         row_season = row.get("season") or row.get("cluster_season")
#         if not row_season:
#             for k, v in row.items():
#                 if isinstance(k, str) and (k.endswith("season") or k.endswith(".season")) and v:
#                     row_season = v
#                     break
#         if row_season:
#             r_clean = clean_season(row_season)
#             if r_clean and r_clean != prod_clean:
#                 validation_error(
#                     f"Season '{row_season}' in {sec_name} does not match the Production Season '{prod_season}' specified in Farmer Identity."
#                 )


# Not used: nothing calls validate_change_request_season_and_year, and the four helpers
# above it (extract_row_dict, extract_season_from_item, extract_year_from_item,
# find_root_crop_sown_record) are used only by it. Its rules are done by the crop sown
# season / year lock (save and approval), each section's season check, and the approval
# season check. Kept commented out for reference.
#
# def extract_row_dict(item):
#     if hasattr(item, "model_dump"):
#         return item.model_dump()
#     if isinstance(item, dict):
#         return item
#     if hasattr(item, "__dict__"):
#         return item.__dict__
#     return {}
#
#
# def extract_season_from_item(item_dict):
#     for key in ("season", "cluster_season", "production_season"):
#         val = item_dict.get(key)
#         if val:
#             return str(val)
#     for k, v in item_dict.items():
#         if isinstance(k, str) and (k.endswith("production_season") or k.endswith("cluster_season") or k.endswith(".season") or k == "season") and v:
#             return str(v)
#     return None
#
#
# def extract_year_from_item(item_dict):
#     for key in ("crop_year",):
#         val = item_dict.get(key)
#         if val:
#             return str(val)
#     for k, v in item_dict.items():
#         if isinstance(k, str) and k.endswith("crop_year") and v:
#             return str(v)
#     return None
#
#
# async def find_root_crop_sown_record(internal_id, session):
#     if not internal_id:
#         return None
#     res = await session.execute(
#         text("SELECT internal_record_id, crop_year, production_season FROM g2p_register_crop_sowns WHERE internal_record_id = :id"),
#         {"id": str(internal_id)}
#     )
#     row = res.fetchone()
#     if row:
#         return row[0], row[1], row[2]
#
#     child_tables = (
#         "g2p_register_plannings",
#         "g2p_register_cultivations",
#         "g2p_register_cultivation_clusters",
#         "g2p_register_clusters",
#         "g2p_register_sowings",
#         "g2p_register_harvests",
#         "g2p_register_productions",
#     )
#     for tbl in child_tables:
#         res_c = await session.execute(
#             text(f"SELECT link_internal_record_id FROM {tbl} WHERE internal_record_id = :id AND link_internal_record_id IS NOT NULL LIMIT 1"),
#             {"id": str(internal_id)}
#         )
#         row_c = res_c.fetchone()
#         if row_c and row_c[0]:
#             res_p = await session.execute(
#                 text("SELECT internal_record_id, crop_year, production_season FROM g2p_register_crop_sowns WHERE internal_record_id = :pid"),
#                 {"pid": str(row_c[0])}
#             )
#             row_p = res_p.fetchone()
#             if row_p:
#                 return row_p[0], row_p[1], row_p[2]
#
#     return None
#
#
# async def validate_change_request_season_and_year(payload, session):
#     internal_id = getattr(payload, "internal_record_id", None)
#     section_id = getattr(payload, "section_id", None)
#     change_items = getattr(payload, "change_payload", None) or []
#
#     if not internal_id:
#         for it in change_items:
#             d = extract_row_dict(it)
#             internal_id = d.get("link_internal_record_id") or d.get("internal_record_id")
#             if internal_id:
#                 break
#
#     if not internal_id:
#         return
#
#     root_data = await find_root_crop_sown_record(internal_id, session)
#     if not root_data:
#         return
#
#     root_id, existing_year, existing_season = root_data
#     if not existing_season:
#         return
#
#     clean_existing_season = clean_season(existing_season)
#
#     is_farmer_identity = section_id in (
#         "cropsown_cropsown_record_section_01",
#         "crop_farmer_lookup",
#         "cropsown_common_intake_record_section_01",
#         "cropsown_intake_record_section_01",
#     )
#
#     section_names = {
#         "cropsown_cropsown_record_section_01": "Farmer Identity",
#         "crop_farmer_lookup": "Farmer lookup",
#         "cropsown_common_intake_record_section_01": "Farmer Identity",
#         "cropsown_intake_record_section_01": "Farmer Identity",
#         "cropsown_planning_details_section_01": "Crop Planning Details",
#         "cropsown_cluster_details_section_01": "Cluster Information Details",
#         "cropsown_cultivation_details_section_01": "Cultivation / Land Preparation Details",
#         "cropsown_cultivation_cluster_details_section_01": "Cultivation Cluster Details",
#         "cropsown_sowing_details_section_01": "Sowing Details",
#         "cropsown_harvest_details_section_01": "Harvest Details",
#         "cropsown_production_details_section_01": "Production Details",
#     }
#     sec_name = section_names.get(section_id, "this section")
#
#     for it in change_items:
#         d = extract_row_dict(it)
#         if is_record_deleted(d):
#             continue
#
#         item_season = extract_season_from_item(d)
#         if item_season:
#             clean_item_season = clean_season(item_season)
#             if clean_item_season and clean_item_season != clean_existing_season:
#                 if is_farmer_identity:
#                     validation_error(
#                         f"Production Season cannot be changed once established for a Crop Sown record (Existing: '{existing_season}', Attempted: '{item_season}')."
#                     )
#                 else:
#                     validation_error(
#                         f"Season '{item_season}' in {sec_name} does not match the Production Season '{existing_season}' specified in Farmer Identity."
#                     )
#
#         if is_farmer_identity:
#             item_year = extract_year_from_item(d)
#             if item_year and existing_year and str(item_year).strip() != str(existing_year).strip():
#                 validation_error(
#                     f"Crop Year cannot be changed once established for a Crop Sown record (Existing: '{existing_year}', Attempted: '{item_year}')."
#                 )


# Retired: Cultivation and Cultivation cluster dates may be earlier than the Planning dates.
# Only the retired checks in the Cultivation and Cultivation cluster services called this;
# kept commented for reference.
# async def validate_cultivation_against_planning(session, section_payload: list[dict], submission_id: str | None):
#     """
#     Rule 3: In Cultivation Intake Form, if a record is ALREADY available in Planning
#     for the Land ID, Crop Name, and Season: check that Cultivation Date >= Planning Date
#     (equal or future date is allowed; past date shows error on Next button).
#     If it's a new record (no planning record exists for this land/crop/season), any date can be given.
#     """
#     master_ids, fayda, crop_year, prod_season = await get_master_records_for_submission(session, submission_id)





#         if not land_id or not cult_date:
#             continue




# Retired: Cultivation and Cultivation cluster dates may be earlier than the Planning dates.
# Only the retired checks in the Cultivation and Cultivation cluster services called this;
# kept commented for reference.
# async def validate_cultivation_cluster_against_planning(session, section_payload: list[dict], submission_id: str | None):
#     """
#     Cluster Cultivation vs Planning date check:
#     If a Planning Cluster record exists for this cluster_name and land_id,
#     Cultivation Date must be >= Planning Date. If none exists, allow any date.
#     """
#     master_ids, fayda, crop_year, prod_season = await get_master_records_for_submission(session, submission_id)





#         if not land_id or not cluster_name or not cult_date:
#             continue




async def validate_sowing_against_cultivation(session, section_payload: list[dict], submission_id: str | None):
    """
    Rule 2 & 5: In Sowing Intake Form:
    - For Independent: Cross-check against Cultivation using Land ID, Crop Name (commodity), and Season.
    - For Cluster: Cross-check against Cultivation Cluster using FPC Name (cluster_name) and Land ID.
    - Date validation: Sowing Date must be equal to or after Cultivation Date.
    """
    master_ids, fayda, crop_year, prod_season = await get_master_records_for_submission(session, submission_id)

    # Sowing may be submitted WITHOUT a prior record (parent / cultivation). When a
    # matching previous-section record exists we still validate the date; when it does
    # not, we bypass instead of blocking.
    # if not master_ids:
    #     validation_error(
    #         f"No active Crop Sown record found for Fayda ID '{fayda}'. Cannot add sowing details."
    #     )

    # 1. Independent Cultivations
    res_ind = await session.execute(
        text("""
            SELECT land_id, commodity, season, actual_cultivation_date, start_gc
            FROM g2p_register_cultivations
            WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'
        """),
        {"m_ids": master_ids}
    )
    cult_ind_rows = list(res_ind.fetchall())

    if submission_id:
        res_iind = await session.execute(
            text("""
                SELECT land_id, commodity, season, actual_cultivation_date, start_gc
                FROM g2p_intake_form_cultivations
                WHERE submission_id = :sid
            """),
            {"sid": submission_id}
        )
        cult_ind_rows.extend(res_iind.fetchall())

    # 2. Clustered Cultivations
    res_cls = await session.execute(
        text("""
            SELECT land_id, cluster_name, start_gc, establishing_date
            FROM g2p_register_cultivation_clusters
            WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'
        """),
        {"m_ids": master_ids}
    )
    cult_cls_rows = list(res_cls.fetchall())

    if submission_id:
        res_icls = await session.execute(
            text("""
                SELECT land_id, cluster_name, start_gc, establishing_date
                FROM g2p_intake_form_cultivation_clusters
                WHERE submission_id = :sid
            """),
            {"sid": submission_id}
        )
        cult_cls_rows.extend(res_icls.fetchall())

    # 3. Planning: the sowing date of an Independent row with no matching Cultivation is
    #    checked against the Planned date instead.
    res_plan = await session.execute(
        text("""
            SELECT land_id, commodity, season, planned_date
            FROM g2p_register_plannings
            WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'
        """),
        {"m_ids": master_ids}
    )
    plan_rows = list(res_plan.fetchall())
    if submission_id:
        res_iplan = await session.execute(
            text("""
                SELECT land_id, commodity, season, planned_date
                FROM g2p_intake_form_plannings
                WHERE submission_id = :sid
            """),
            {"sid": submission_id}
        )
        plan_rows.extend(res_iplan.fetchall())

    for row in section_payload or []:
        if is_record_deleted(row):
            continue

        # Clustered: Land ID (cluster) against Cultivation cluster; Independent: Land ID
        # against Cultivation. A row with both ticked is checked on both sides.
        cluster_land_id, land_id = row_lands(row)
        sow_date = parse_date_flexible(row.get("sowing_date"))

        if cluster_land_id:
            cluster_name = str(row.get("cluster_name") or "").strip()
            if not cluster_name:
                validation_error("Farmers Production Cluster Name is required for clustered Sowing.")

            matched_cluster = None
            for c_land, c_cname, c_start, c_est in cult_cls_rows:
                if str(c_land or "").strip() == cluster_land_id and str(c_cname or "").strip().upper() == cluster_name.upper():
                    matched_cluster = (c_start, c_est)
                    break

            # Validate date only when a matching Cultivation Cluster exists; otherwise bypass.
            if matched_cluster:
                cult_date = parse_date_flexible(matched_cluster[0] or matched_cluster[1])
                if sow_date and cult_date and sow_date < cult_date:
                    validation_error(
                        f"Sowing Date ({ethiopian_date_text(sow_date)}) cannot be earlier than "
                        f"Cultivation Cluster Date ({ethiopian_date_text(cult_date)}) for Farmers Production Cluster Name '{cluster_name}' and Land ID (cluster) '{cluster_land_id}'."
                    )
        if land_id:
            commodity = str(row.get("commodity") or "").strip()
            season = str(row.get("season") or row.get("cluster_season") or prod_season or "").strip()

            land_matched = False
            full_matched_row = None

            for c_land, c_comm, c_season, c_act_date, c_start in cult_ind_rows:
                if str(c_land or "").strip() == land_id:
                    land_matched = True
                    if commodity_matches(commodity, c_comm) and season_matches(season, c_season):
                        full_matched_row = (c_act_date, c_start)
                        break

            # Validate date only when a matching Cultivation exists (Land ID + Crop +
            # Season); otherwise bypass — Sowing may be submitted without a prior record.
            if full_matched_row:
                cult_date = parse_date_flexible(full_matched_row[0] or full_matched_row[1])
                if sow_date and cult_date and sow_date < cult_date:
                    validation_error(
                        f"Sowing Date ({ethiopian_date_text(sow_date)}) cannot be earlier than "
                        f"Cultivation Date ({ethiopian_date_text(cult_date)}) for Land ID '{land_id}' and Crop '{_crop_name(commodity)}'."
                    )
            else:
                # No matching Cultivation: the matching Planning row's Planned date, if any.
                for p_land, p_comm, p_season, p_date in plan_rows:
                    if (str(p_land or "").strip() == land_id and commodity_matches(commodity, p_comm)
                            and season_matches(season, p_season)):
                        plan_date = parse_date_flexible(p_date)
                        if sow_date and plan_date and sow_date < plan_date:
                            validation_error(
                                f"Sowing Date ({ethiopian_date_text(sow_date)}) cannot be earlier than "
                                f"Planned Date ({ethiopian_date_text(plan_date)}) in Planning for Land ID '{land_id}' and Crop '{_crop_name(commodity)}'."
                            )
                        break


# Not used: nothing calls validate_infestation_against_sowing. The infestation service's
# own _validate_infestation_after_sowing does the same check and runs on save and at
# approval. Kept commented out for reference.
#
# async def validate_infestation_against_sowing(session, section_payload: list[dict], submission_id: str | None):
#     """
#     Rule 6: Infestation incident details must check against Sowing.
#     - Independent: check Land ID and Crop Name (commodity / crop_type_affected).
#     - Cluster: check FPC Name (cluster_name) and Land ID.
#     - Date check: Observation Date >= Sowing Date.
#     """
#     master_ids, fayda, crop_year, prod_season = await get_master_records_for_submission(session, submission_id)
#
#     if not master_ids:
#         validation_error(
#             f"No active Crop Sown record found for Fayda ID '{fayda}'. Cannot add infestation incident details."
#         )
#
#     sowings = []
#     if master_ids:
#         res_s = await session.execute(
#             text("""
#                 SELECT land_id, commodity, cluster_name, sowing_date, cluster_status
#                 FROM g2p_register_sowings
#                 WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'
#             """),
#             {"m_ids": master_ids}
#         )
#         sowings.extend(res_s.fetchall())
#
#     if submission_id:
#         res_is = await session.execute(
#             text("""
#                 SELECT land_id, commodity, cluster_name, sowing_date, cluster_status
#                 FROM g2p_intake_form_sowings
#                 WHERE submission_id = :sid
#             """),
#             {"sid": submission_id}
#         )
#         sowings.extend(res_is.fetchall())
#
#     for row in section_payload or []:
#         if is_record_deleted(row):
#             continue
#
#         land_id = str(row.get("land_id") or "").strip()
#         if not land_id:
#             continue
#
#         obs_date = parse_date_flexible(row.get("observation_date"))
#         is_cluster = is_clustered_row(row)
#
#         if is_cluster:
#             cluster_name = str(row.get("cluster_name") or "").strip()
#             if not cluster_name:
#                 validation_error("Farmers Production Cluster Name is required for clustered Infestation.")
#
#             cluster_matched = False
#             matched_sowing = None
#             for s_land, s_comm, s_cname, s_date, s_cstatus in sowings:
#                 if str(s_land or "").strip() == land_id and str(s_cname or "").strip().upper() == cluster_name.upper():
#                     cluster_matched = True
#                     matched_sowing = s_date
#                     break
#
#             if not cluster_matched:
#                 validation_error(
#                     f"No active Sowing record found for Farmers Production Cluster Name '{cluster_name}' and Land ID '{land_id}' under this Crop Sown record. "
#                     f"Infestation incident can only be reported for a sown cluster."
#                 )
#
#             sow_date = parse_date_flexible(matched_sowing)
#             if obs_date and sow_date and obs_date <= sow_date:
#                 validation_error(
#                     f"Infestation Observation Date ({obs_date.strftime('%d/%m/%Y')}) must be after "
#                     f"Sowing Date ({sow_date.strftime('%d/%m/%Y')}) for Farmers Production Cluster Name '{cluster_name}' and Land ID '{land_id}'."
#                 )
#         else:
#             commodity = str(row.get("commodity") or row.get("crop_type_affected") or "").strip()
#             land_matched = False
#             sowing_matched = False
#             matched_sowing_date = None
#
#             for s_land, s_comm, s_cname, s_date, s_cstatus in sowings:
#                 if str(s_land or "").strip() == land_id:
#                     land_matched = True
#                     if commodity_matches(commodity, s_comm):
#                         sowing_matched = True
#                         matched_sowing_date = s_date
#                         break
#
#             if not land_matched:
#                 validation_error(
#                     f"Land ID '{land_id}' in Infestation Incident does not match any Land ID specified in Sowing for this record."
#                 )
#
#             if not sowing_matched:
#                 validation_error(
#                     f"No active Sowing record found for Land ID '{land_id}' and Crop '{commodity}' under this Crop Sown record. "
#                     f"Infestation incident can only be reported for an existing Sowing record."
#                 )
#
#             sow_date = parse_date_flexible(matched_sowing_date)
#             if obs_date and sow_date and obs_date <= sow_date:
#                 validation_error(
#                     f"Infestation Observation Date ({obs_date.strftime('%d/%m/%Y')}) must be after "
#                     f"Sowing Date ({sow_date.strftime('%d/%m/%Y')}) for Land ID '{land_id}' and Crop '{commodity}'."
#                 )


async def validate_harvest_against_sowing(session, section_payload: list[dict], submission_id: str | None):
    """
    Rule 1, 2, 5: Harvest Details validation against Sowing:
    - For Independent: Cross-check against Sowing using Land ID, Crop Name (commodity), and Season.
    - For Cluster: Cross-check against Sowing using FPC Name (cluster_name) and Land ID.
    - Date validation: Harvest Date must be equal to or after Sowing Date.
    """
    master_ids, fayda, crop_year, prod_season = await get_master_records_for_submission(session, submission_id)

    # Harvest may be submitted WITHOUT a prior record (parent / sowing). When a matching
    # Sowing exists we still validate the date; when it does not, we bypass.
    # if not master_ids:
    #     validation_error(
    #         f"No active Crop Sown record found for Fayda ID '{fayda}'. Cannot add harvest details."
    #     )

    sowings = []
    if master_ids:
        res_s = await session.execute(
            text("""
                SELECT land_id, commodity, cluster_name, season, cluster_season, sowing_date, cluster_status, cluster_land_id
                FROM g2p_register_sowings
                WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'
            """),
            {"m_ids": master_ids}
        )
        sowings.extend(res_s.fetchall())

    if submission_id:
        res_is = await session.execute(
            text("""
                SELECT land_id, commodity, cluster_name, season, cluster_season, sowing_date, cluster_status, cluster_land_id
                FROM g2p_intake_form_sowings
                WHERE submission_id = :sid
            """),
            {"sid": submission_id}
        )
        sowings.extend(res_is.fetchall())

    # An Independent row with no matching Sowing is checked against the matching
    # Cultivation's date, then the matching Planning row's Planned date.
    earlier = {}
    for name, table, date_sql in (("Cultivation Date", "cultivations", "COALESCE(actual_cultivation_date, start_gc)"),
                                  ("Planned Date in Planning", "plannings", "planned_date")):
        rows = []
        if master_ids:
            rows += (await session.execute(
                text(f"SELECT land_id, commodity, season, {date_sql} FROM g2p_register_{table} "
                     "WHERE link_internal_record_id = ANY(:m_ids) AND record_status = 'ACTIVE'"),
                {"m_ids": master_ids})).fetchall()
        if submission_id:
            rows += (await session.execute(
                text(f"SELECT land_id, commodity, season, {date_sql} FROM g2p_intake_form_{table} WHERE submission_id = :sid"),
                {"sid": submission_id})).fetchall()
        earlier[name] = rows

    for row in section_payload or []:
        if is_record_deleted(row):
            continue

        # Clustered: Land ID (cluster) against the clustered Sowing; Independent: Land ID
        # against the independent Sowing. A row with both ticked is checked on both sides.
        cluster_land_id, land_id = row_lands(row)

        if cluster_land_id:
            cluster_name = str(row.get("cluster_name") or "").strip()
            harvest_date = parse_date_flexible(row.get("cluster_harvest_date") or row.get("harvest_date"))

            if not cluster_name:
                validation_error("Farmers Production Cluster Name is required for clustered Harvest.")

            cluster_matched = False
            matched_sowing_date = None
            for s_land, s_comm, s_cname, s_season, s_cseason, s_date, s_cstatus, s_cland in sowings:
                if str(s_cland or "").strip() == cluster_land_id and str(s_cname or "").strip().upper() == cluster_name.upper():
                    cluster_matched = True
                    matched_sowing_date = s_date
                    break

            # Validate date only when a matching Sowing cluster exists; otherwise bypass.
            if cluster_matched:
                sow_date = parse_date_flexible(matched_sowing_date)
                if harvest_date and sow_date and harvest_date <= sow_date:
                    validation_error(
                        f"Harvest Date ({ethiopian_date_text(harvest_date)}) must be after "
                        f"Sowing Date ({ethiopian_date_text(sow_date)}) for Farmers Production Cluster Name '{cluster_name}' and Land ID (cluster) '{cluster_land_id}'."
                    )
        if land_id:
            commodity = str(row.get("commodity") or "").strip()
            harvest_date = parse_date_flexible(row.get("harvest_date"))
            season = str(row.get("season") or prod_season or "").strip()

            land_matched = False
            sowing_matched = False
            matched_sowing_date = None

            for s_land, s_comm, s_cname, s_season, s_cseason, s_date, s_cstatus, s_cland in sowings:
                if str(s_land or "").strip() == land_id:
                    land_matched = True
                    s_sn = s_season or s_cseason
                    if commodity_matches(commodity, s_comm) and season_matches(season, s_sn):
                        sowing_matched = True
                        matched_sowing_date = s_date
                        break

            # A Land ID that earlier sections of this farmer, year and season already hold
            # (Sowing first, else Cultivation, else Planning) may only harvest a crop recorded
            # for it there. A land no earlier section holds is not refused.
            if commodity and not sowing_matched:
                land_crops = [
                    ("Sowing", [s[1] for s in sowings if str(s[0] or "").strip() == land_id
                                and season_matches(season, s[3] or s[4])]),
                    ("Cultivation", [r[1] for r in earlier["Cultivation Date"]
                                     if str(r[0] or "").strip() == land_id and season_matches(season, r[2])]),
                    ("Planning", [r[1] for r in earlier["Planned Date in Planning"]
                                  if str(r[0] or "").strip() == land_id and season_matches(season, r[2])]),
                ]
                for stage, crops in land_crops:
                    crops = sorted({str(c).strip() for c in crops if c and str(c).strip()})
                    if not crops:
                        continue
                    if not any(commodity_matches(commodity, c) for c in crops):
                        validation_error(
                            f"Crop '{_crop_name(commodity)}' is not recorded for Land ID '{land_id}' in {stage}. "
                            f"Harvest a crop recorded for this land ({', '.join(sorted({_crop_name(c) for c in crops}))}), or check the Land ID."
                        )
                    break

            # Validate date only when a matching Sowing exists (Land ID + Crop + Season);
            # otherwise bypass — Harvest may be submitted without a prior Sowing record.
            if sowing_matched:
                sow_date = parse_date_flexible(matched_sowing_date)
                if harvest_date and sow_date and harvest_date <= sow_date:
                    validation_error(
                        f"Harvest Date ({ethiopian_date_text(harvest_date)}) must be after "
                        f"Sowing Date ({ethiopian_date_text(sow_date)}) for Land ID '{land_id}' and Crop '{_crop_name(commodity)}'."
                    )
            else:
                # No matching Sowing: the first of Cultivation, then Planning, that matches.
                for stage, rows in earlier.items():
                    match = next((r for r in rows if str(r[0] or "").strip() == land_id
                                  and commodity_matches(commodity, r[1]) and season_matches(season, r[2])), None)
                    if match is None:
                        continue
                    earlier_date = parse_date_flexible(match[3])
                    if harvest_date and earlier_date and harvest_date <= earlier_date:
                        validation_error(
                            f"Harvest Date ({ethiopian_date_text(harvest_date)}) must be after "
                            f"{stage} ({ethiopian_date_text(earlier_date)}) for Land ID '{land_id}' and Crop '{_crop_name(commodity)}'."
                        )
                    break
