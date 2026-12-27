"""A Land ID has one location for a farmer: rows giving a location for the same Land ID
(Planning, Cultivation, Independent Sowing and Harvest) must agree on Region, Zone, Woreda and
Kebele, within the rows saved, with the intake's other sections and with the farmer's
registered crop records. Only levels both rows fill in are compared, and only on rows an ODK, file or
other template marked in sync_id: a form row takes the location as the Farmer Registry holds it."""
import asyncio
from types import SimpleNamespace

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import land_location  # noqa: E402
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_planning import (  # noqa: E402
    G2PRegisterDomainServicePlanning,
)

A = {"region": "ET04", "zone": "ET0404", "woreda": "ET040401", "kebele": "ET04040101"}
B = {"region": "ET07", "zone": "ET0701", "woreda": "ET070101", "kebele": "ET07010101"}


def plan(commodity, location, land_id="LAND-001"):
    return {"land_id": land_id, "season": "SEASON_MEHER", "production_season": "SEASON_MEHER", "commodity": commodity, "land_area": 2,
            "planned_area": 1, "sync_id": "INGESTED", **location}


def refused(call):
    with pytest.raises(G2PRegistryException) as error:
        call()
    return error.value.message


def test_two_planning_rows_of_one_land_id_with_two_locations_are_refused():
    rows = [plan("CROP_TEFF", A), plan("CROP_BARLEY", B)]
    message = refused(lambda: asyncio.run(G2PRegisterDomainServicePlanning().validate_domain_attributes(rows)))
    assert message == ("Land ID 'LAND-001' is already recorded with Region 'ET04' in another row, not 'ET07'. "
                       "A Land ID has one location for a farmer: correct the location or the Land ID.")


def test_one_location_per_land_id_is_accepted():
    asyncio.run(G2PRegisterDomainServicePlanning().validate_domain_attributes(
        [plan("CROP_TEFF", A), plan("CROP_BARLEY", A), plan("CROP_TEFF", B, land_id="LAND-002")]))


def test_only_levels_both_rows_fill_in_are_compared():
    land_location.validate_rows_one_location([plan("CROP_TEFF", {"region": "ET04"}), plan("CROP_BARLEY", A)])
    land_location.validate_rows_one_location([plan("CROP_TEFF", {}), plan("CROP_BARLEY", B)])
    assert "Kebele 'ET04040101'" in refused(lambda: land_location.validate_rows_one_location(
        [plan("CROP_TEFF", A), plan("CROP_BARLEY", {**A, "kebele": "ET04040102"})]))


def test_the_clustered_side_and_deleted_rows_are_not_compared():
    clustered = {"cluster_status": ["CLUSTERED"], "cluster_land_id": "LAND-001", "land_id": "LAND-001", "sync_id": "INGESTED",
                 **B}
    land_location.validate_rows_one_location([plan("CROP_TEFF", A), clustered])
    land_location.validate_rows_one_location([plan("CROP_TEFF", A), {**plan("CROP_BARLEY", B), "_delete": True}])


class Session:
    """Answers each statement from the rows of the first table it names."""

    def __init__(self, rows):
        self.rows, self.queries = rows, []

    async def execute(self, statement, params=None):
        sql = str(statement)
        self.queries.append(sql)
        table = next((t for t in self.rows if f" {t} " in sql), None)
        hit = self.rows.get(table, [])
        one = lambda: hit[0] if hit else None
        return SimpleNamespace(fetchall=lambda: hit, first=one, fetchone=one)


def location_row(land_id, location, *extra):
    return (land_id, *[location.get(k) for k, _ in land_location.LEVELS], *extra)


def check(rows, records, own="plannings"):
    asyncio.run(land_location.validate_farmer_land_locations(Session(rows), records, "sub-1", own))


FARMER = {"g2p_intake_form_crop_sowns": [("FR-1234567890", None, "2026", "SEASON_MEHER")],
          "g2p_register_crop_sowns": [("rec-1", "2026", "SEASON_MEHER")]}


def test_a_location_the_farmers_records_give_differently_is_refused():
    rows = {**FARMER, "g2p_register_cultivations": [location_row("LAND-001", A, "cult-1")]}
    assert "with Region 'ET04' in this farmer's Cultivation records, not 'ET07'" in \
        refused(lambda: check(rows, [plan("CROP_TEFF", B)]))
    check(rows, [plan("CROP_TEFF", A)])


def test_a_location_another_section_of_the_intake_gives_differently_is_refused():
    rows = {"g2p_intake_form_plannings": [location_row("LAND-001", A)]}
    assert "in Planning of this intake" in refused(lambda: check(rows, [plan("CROP_TEFF", B)], own="sowings"))


@pytest.mark.parametrize("name", ["Bensa 01", "Example kebele", " example "])
def test_a_stored_kebele_name_alone_does_not_refuse_codes(name):
    alone = {"kebele": name}
    check({**FARMER, "g2p_register_cultivations": [location_row("LAND-001", alone, "cult-1")]}, [plan("CROP_TEFF", A)])
    check({"g2p_intake_form_plannings": [location_row("LAND-001", alone)]}, [plan("CROP_TEFF", A)], own="sowings")


@pytest.mark.parametrize("stored", [
    {"kebele": "ET07010101"}, {"kebele": "40404888003"}, {"kebele": "03113151299_pula_new"},
    {**A, "kebele": "Example kebele"}, {"region": "ET07"}])
def test_any_other_stored_location_is_still_compared(stored):
    rows = {**FARMER, "g2p_register_cultivations": [location_row("LAND-001", stored, "cult-1")]}
    assert "is already recorded with" in refused(lambda: check(rows, [plan("CROP_TEFF", A)]))


def test_the_sections_own_saved_rows_and_the_record_being_edited_are_skipped():
    # Saving Planning again replaces its saved rows; editing a record changes its stored location.
    check({"g2p_intake_form_plannings": [location_row("LAND-001", A)]}, [plan("CROP_TEFF", B)], own="plannings")
    rows = {**FARMER, "g2p_register_plannings": [location_row("LAND-001", A, "plan-1")]}
    check(rows, [{**plan("CROP_TEFF", B), "internal_record_id": "plan-1"}])
    assert "this farmer's Planning records" in refused(
        lambda: check(rows, [{**plan("CROP_TEFF", B), "internal_record_id": "plan-2"}]))
