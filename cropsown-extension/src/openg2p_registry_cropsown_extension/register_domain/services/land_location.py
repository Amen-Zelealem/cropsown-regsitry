"""One Land ID, one location, for a farmer.

A Land ID names one plot, so every row of a farmer that gives a location for the same Land ID
(Planning, Cultivation, and the Independent side of Sowing and Harvest) must give the same
Region, Zone, Woreda and Kebele. Only levels both rows fill in are compared; a row without a
location is not compared. Checked within the rows saved, against the intake's other sections,
and against the farmer's registered crop records of any crop year and season.
"""
from sqlalchemy import text

from .cropsown_intake_validation_service import is_record_deleted, row_lands
from .domain_validation_utils import validation_error

LEVELS = (("region", "Region"), ("zone", "Zone"), ("woreda", "Woreda"), ("kebele", "Kebele"))
# Location-bearing sections: table suffix and name.
SECTIONS = (("plannings", "Planning"), ("cultivations", "Cultivation"),
            ("sowings", "Sowing"), ("harvests", "Harvest"))
_COLUMNS = "TRIM(land_id), " + ", ".join(key for key, _ in LEVELS)


def location_of(row) -> dict:
    """{level: value} of the levels the row fills in; row is a dict or a (land, *levels) tuple."""
    values = [row.get(key) for key, _ in LEVELS] if isinstance(row, dict) else list(row[1:])
    return {key: str(value).strip() for (key, _), value in zip(LEVELS, values)
            if value is not None and str(value).strip()}


def first_difference(one: dict, other: dict):
    """(level name, one's value, other's value) of the first level both fill in differently."""
    for key, label in LEVELS:
        if key in one and key in other and one[key] != other[key]:
            return label, one[key], other[key]
    return None


def _refuse(land_id, difference, where):
    label, mine, theirs = difference
    validation_error(
        f"Land ID '{land_id}' is already recorded with {label} '{theirs}'{where}, not '{mine}'. "
        "A Land ID has one location for a farmer: correct the location or the Land ID."
    )


def validate_rows_one_location(records: list[dict]) -> None:
    """The rows saved together give one location per Land ID."""
    seen: dict[str, dict] = {}
    for record in records or []:
        if not isinstance(record, dict) or is_record_deleted(record):
            continue
        _, land_id = row_lands(record)
        location = location_of(record)
        if not land_id or not location:
            continue
        if land_id in seen:
            difference = first_difference(location, seen[land_id])
            if difference:
                _refuse(land_id, difference, " in another row")
            seen[land_id] = {**seen[land_id], **location}
        else:
            seen[land_id] = location


def section_check(own_section: str):
    """The cross-record check of the section whose intake table ends in `own_section`, for
    run_previous_section_validation: the section's own saved rows are skipped, because this
    save replaces them."""

    async def check(session, rows, submission_id):
        await validate_farmer_land_locations(session, rows, submission_id, own_section)

    return check


async def validate_farmer_land_locations(session, rows, submission_id, own_section: str) -> None:
    """Each Land ID of the rows keeps the location the intake's other sections and the
    farmer's registered crop records (any crop year and season) give it."""
    wanted: dict[str, tuple[dict, set]] = {}
    for record in rows or []:
        if not isinstance(record, dict) or is_record_deleted(record):
            continue
        _, land_id = row_lands(record)
        location = location_of(record)
        if land_id and location:
            own_ids = {str(record[k]) for k in ("internal_record_id", "id") if record.get(k)}
            known, ids = wanted.get(land_id, ({}, set()))
            wanted[land_id] = ({**known, **location}, ids | own_ids)
    if not wanted or not submission_id:
        return
    lands = list(wanted)
    for table, name in SECTIONS:
        if table == own_section:
            continue
        found = (await session.execute(
            text(f"SELECT {_COLUMNS} FROM g2p_intake_form_{table} "
                 "WHERE submission_id = :sid AND TRIM(land_id) = ANY(:lands)"),
            {"sid": str(submission_id), "lands": lands})).fetchall()
        _compare(found, wanted, f" in {name} of this intake")

    farmer = (await session.execute(
        text("SELECT farmer_id FROM g2p_intake_form_crop_sowns WHERE submission_id = :sid "
             "AND NULLIF(TRIM(farmer_id), '') IS NOT NULL LIMIT 1"),
        {"sid": str(submission_id)})).first()
    if not farmer:
        return
    records = [str(r[0]) for r in (await session.execute(
        text("SELECT internal_record_id FROM g2p_register_crop_sowns "
             "WHERE TRIM(farmer_id) = :farmer AND record_status = 'ACTIVE'"),
        {"farmer": str(farmer[0]).strip()})).fetchall()]
    if not records:
        return
    for table, name in SECTIONS:
        found = (await session.execute(
            text(f"SELECT {_COLUMNS}, internal_record_id FROM g2p_register_{table} "
                 "WHERE link_internal_record_id = ANY(:ids) AND record_status = 'ACTIVE' "
                 "AND TRIM(land_id) = ANY(:lands)"),
            {"ids": records, "lands": lands})).fetchall()
        _compare(found, wanted, f" in this farmer's {name} records", skip_own=True)


def _compare(found, wanted, where, skip_own=False):
    for row in found:
        land_id = str(row[0] or "").strip()
        if land_id not in wanted:
            continue
        location, own_ids = wanted[land_id]
        if skip_own and str(row[-1]) in own_ids:
            continue  # the record being edited: its stored location is the one being changed
        difference = first_difference(location, location_of(tuple(row[:1 + len(LEVELS)])))
        if difference:
            _refuse(land_id, difference, where)
