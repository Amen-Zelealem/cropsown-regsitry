"""Details a Cultivation row takes from the Planning row it names.

The Cultivation row names a Planning row by its Land ID. The details Planning already holds are
filled in where the row has none, instead of being entered again: the land and its location, the
Season, the Crop, the crop's location and the crop's own details. Values the user typed are never replaced (Cultivation
may differ from Planning, so a fill is only a default), and the actual, as opposed to planned,
quantities, dates and areas are left for the user.
"""

from .domain_validation_utils import is_blank

# Cultivation and Planning name these columns alike.
# What describes the land (and the season of the intake it belongs to): taken from any Planning
# row of the Land ID.
LAND_DETAILS = (
    "land_area", "ownership_type", "soil_fertility_type", "plot_category",
    "region", "zone", "woreda", "kebele", "other_kebele", "latitude", "longitude", "season",
)
# What describes the planned crop: taken only from a Planning row of the same crop, so that a
# Cultivation row for another crop does not inherit the variety or water source planned for this one.
CROP_DETAILS = (
    "crop_variety", "crop_category", "local_name", "scientific_name", "cropping_system",
    "seed_variety", "water_source", "water_source_method", "water_source_frequency",
    "start_gc", "end_gc", "crop_latitude", "crop_longitude",
)
PLANNING_PREFILL = ("commodity", *LAND_DETAILS, *CROP_DETAILS)


def _same(first, second) -> bool:
    return str(first).strip().lower() == str(second).strip().lower()


def fill_from_planning(record: dict, planning) -> None:
    """Fill the empty columns of record from the Planning row (a mapping), in place.

    The Crop is filled only when the Land ID has one Planning row ("match_count"), so that a row
    left without a Crop is not given one of several by chance."""
    for column in LAND_DETAILS:
        value = planning.get(column)
        if is_blank(record.get(column)) and not is_blank(value):
            record[column] = value
    crop = planning.get("commodity")
    if is_blank(record.get("commodity")) and not is_blank(crop) and planning.get("match_count", 1) == 1:
        record["commodity"] = crop
    if is_blank(crop) or is_blank(record.get("commodity")) or not _same(crop, record["commodity"]):
        return
    for column in CROP_DETAILS:
        value = planning.get(column)
        if is_blank(record.get(column)) and not is_blank(value):
            record[column] = value
