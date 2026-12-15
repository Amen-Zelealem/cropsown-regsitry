"""Land and crop details a Cultivation row takes from the Planning row it names.

With "Is planning record created?" = Yes the Cultivation row points at a Planning row of the
same Land ID; the details Planning already holds are filled in where the row has none, instead
of being entered again. Values the user typed are never replaced, and the actual (as opposed
to planned) quantities, dates and areas are left for the user.
"""

from .domain_validation_utils import is_blank

# Cultivation and Planning name these columns alike.
PLANNING_PREFILL = (
    "land_area", "ownership_type", "soil_fertility_type", "plot_category",
    "region", "zone", "woreda", "kebele", "latitude", "longitude",
    "crop_variety", "crop_category", "local_name", "scientific_name", "cropping_system",
    "seed_variety", "water_source", "water_source_method", "water_source_frequency",
    "start_gc", "end_gc",
)


def fill_from_planning(record: dict, planning) -> None:
    """Fill the empty columns of record from the Planning row (a mapping), in place."""
    for column in PLANNING_PREFILL:
        value = planning.get(column)
        if is_blank(record.get(column)) and not is_blank(value):
            record[column] = value
