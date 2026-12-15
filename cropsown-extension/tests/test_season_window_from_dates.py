"""The season window is entered once, as Start and End date on the picker.

Start/End Day and Month are not asked for as number boxes; the server works
them out from the dates on save, and the dates win when both are sent.
"""

import pytest
from seed_rows import sections, widgets

def test_the_form_has_no_day_and_month_number_boxes():
    keys = {str(w.get("widget-data-path") or w.get("column-key")).split(".")[-1]
            for schema in sections().values() for w in widgets(schema)}
    assert not keys & {"start_month", "start_day", "end_month", "end_day"}
    assert {"start_gc", "end_gc"} <= keys


def test_day_and_month_come_from_the_dates():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_cropsown_extension.register_domain.services.domain_compute_utils import (
        compute_season_parts,
    )

    record = {"start_gc": "2025-09-11", "end_gc": "2026-01-30", "start_month": 3, "start_day": 1}
    compute_season_parts(record)
    assert (record["start_month"], record["start_day"]) == (9, 11)
    assert (record["end_month"], record["end_day"]) == (1, 30)


def test_day_and_month_sent_without_dates_are_kept():
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_cropsown_extension.register_domain.services.domain_compute_utils import (
        compute_season_parts,
    )

    record = {"start_month": 9, "start_day": 11, "end_month": 1, "end_day": 30}
    compute_season_parts(record)
    assert record == {"start_month": 9, "start_day": 11, "end_month": 1, "end_day": 30}
