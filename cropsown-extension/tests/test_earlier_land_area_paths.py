"""The Total land area rule on the file import and change request paths, and which earlier row it
reads when a stage holds the same Land ID more than once."""
import asyncio
import sqlite3
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.schemas.change_request import ChangeRequestRequestPayload  # noqa: E402
from openg2p_registry_core.services.g2p_register_change_request_service import (  # noqa: E402
    G2PRegisterChangeRequestService,
)

from openg2p_registry_cropsown_extension.register_domain.services import (  # noqa: E402
    cropsown_intake_validation_service as checks,
)
from test_cross_stage_land_and_crop import (  # noqa: E402
    CULTIVATED, CULTIVATION, HARVEST, MARK, PLANNED, SOWING, SOWN, Session, changed_area, not_cultivated, refused, save,
    stage,
)
from test_file_import import BASE, render  # noqa: E402


class Database:
    """One earlier-stage table in SQLite, so the ORDER BY of the query is really applied."""

    def __init__(self, rows):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE earlier_plannings "
                        "(link TEXT, land_id TEXT, land_area NUMERIC, last_approved_at TEXT)")
        self.db.executemany("INSERT INTO earlier_plannings VALUES ('rec-1', '9657', ?, ?)", rows)

    async def execute(self, statement, params=None):
        cursor = self.db.execute(str(statement), params or {})
        return SimpleNamespace(first=cursor.fetchone)


def chosen(rows, newest_first=True):
    found = asyncio.run(checks._earlier_land(
        Database(rows), ("plannings",), "land_area", "earlier_", "link = :link",
        {"link": "rec-1", "land": "9657"}, newest_first=newest_first))
    return found and found[0]


@pytest.mark.parametrize("order", [1, -1])
def test_the_most_recently_approved_row_with_a_total_area_is_read(order):
    rows = [(50, "2026-05-01"), (30, "2026-06-01"), (0, "2026-07-01"), (None, "2026-08-01")]
    assert chosen(rows[::order]) == 30


@pytest.mark.parametrize("order", [1, -1])
def test_rows_approved_together_or_not_yet_approved_give_the_largest_area(order):
    rows = [(25, "2026-06-01"), (50, "2026-06-01")]
    assert chosen(rows[::order]) == 50
    assert chosen(rows[::order], newest_first=False) == 50


FILE_ROW = {**BASE, "land_id": "9657", "commodity": "faba_bean"}
WINDOW = {"season": "SEASON_MEHER", "start_month": "6", "start_day": "1", "end_month": "11", "end_day": "30"}
FILE_FORMS = [
    ("cultivation", CULTIVATION, "cs_cultivation_details", {**WINDOW, "is_planning_record_created": "no"}, PLANNED, "Planning"),
    ("sowing", SOWING, "cs_sowing_details",
     {"season": "SEASON_MEHER", "is_land_recorded": "no", "area_sown": "10", "sowing_date": "2026-10-10"}, CULTIVATED, "Cultivation"),
    ("harvesting", HARVEST, "cs_harvest_details",
     {"is_land_recorded": "no", "area_harvested": "8", "qty_harvested": "8", "harvest_date": "2026-10-18"}, SOWN, "Cultivation"),
]


@pytest.mark.parametrize("form, service, section, extra, earlier, stage_name", FILE_FORMS)
def test_a_file_row_with_a_changed_total_land_area_is_refused(form, service, section, extra, earlier, stage_name):
    def rows(area):
        return render(form, {**FILE_ROW, **extra, "land_area": area})[section]

    save(service, rows("30"), Session(**earlier))
    assert refused(service, rows("20"), Session(**earlier)) == changed_area(20, stage_name)


def change(service, row, session):
    """The rows of a change request, validated as the platform does it: no submission, no session. The platform
    lets no change request carry the mark, so a correction follows the rules of the form; with the mark the
    earlier rows are still found through the record that is edited."""
    payload = ChangeRequestRequestPayload(change_payload=[row])
    records = G2PRegisterChangeRequestService._records_from_change_request_payload(payload)

    @asynccontextmanager
    async def opened():
        yield session

    with patch("openg2p_fastapi_common.context.get_async_session_maker", return_value=opened):
        asyncio.run(service().validate_domain_attributes(records))


CHANGES = [
    (CULTIVATION, "cultivations", {"is_planning_record_created": False, "actual_crop_area": 10}, PLANNED,
     "Planning"),
    (SOWING, "sowings", {"cluster_status": ["INDEPENDENT"], "is_land_recorded": False, "area_sown": 10,
                         "sowing_date": "2026-10-10"}, CULTIVATED, "Cultivation"),
    (HARVEST, "harvests", {"cluster_status": ["INDEPENDENT"], "is_land_recorded": False, "area_harvested": 8,
                           "harvest_date": "2026-10-18"}, SOWN, "Cultivation"),
]


@pytest.mark.parametrize("linked", [True, False])
@pytest.mark.parametrize("service, own, extra, earlier, stage_name", CHANGES)
def test_a_change_request_may_change_the_total_land_area_unless_its_row_is_marked(service, own, extra, earlier, stage_name, linked):
    edited = {"internal_record_id": "row-1", "link_internal_record_id": "rec-1"}
    session = Session(**{**earlier, own: [*earlier.get(own, []), edited]})
    session.tables["g2p_register_crop_sowns"] = [{"production_season": "SEASON_MEHER"}]
    row = {"edit_action": "UPDATE", "internal_record_id": "row-1", **stage(30, **extra)}
    if linked:
        row["link_internal_record_id"] = "rec-1"
    change(service, {**row, **MARK}, session)
    change(service, {**row, "land_area": 20}, session)
    with pytest.raises(Exception) as error:
        change(service, {**row, "land_area": 20, **MARK}, session)
    assert error.value.message == changed_area(20, stage_name)


def test_a_file_sowing_of_a_crop_cultivation_did_not_record_is_refused():
    def rows(crop):
        extra = {**FILE_FORMS[1][3], "land_area": "30", "commodity": crop}
        return render("sowing", {**FILE_ROW, **extra})["cs_sowing_details"]

    save(SOWING, rows("faba_bean"), Session(**CULTIVATED))
    assert refused(SOWING, rows("teff"), Session(**CULTIVATED)) == not_cultivated()


@pytest.mark.parametrize("linked", [True, False])
def test_a_change_request_may_name_a_crop_cultivation_did_not_record_unless_its_row_is_marked(linked):
    _, own, extra, earlier, _ = CHANGES[1]
    edited = {"internal_record_id": "row-1", "link_internal_record_id": "rec-1"}
    session = Session(**{**earlier, own: [edited]})
    session.tables["g2p_register_crop_sowns"] = [{"production_season": "SEASON_MEHER"}]
    row = {"edit_action": "UPDATE", "internal_record_id": "row-1", **stage(30, **extra)}
    if linked:
        row["link_internal_record_id"] = "rec-1"
    change(SOWING, {**row, **MARK}, session)
    change(SOWING, {**row, "commodity": "teff"}, session)
    with pytest.raises(Exception) as error:
        change(SOWING, {**row, "commodity": "teff", **MARK}, session)
    assert error.value.message == not_cultivated()
