"""Harvest on a Land ID that earlier sections already hold (Sowing first, else Cultivation, else
Planning, of the same farmer, crop year and season) may only harvest a crop recorded for that
land there. A changed crop no longer slips past the Harvest date check either. A Land ID that
no earlier section holds is not refused: an earlier record is still not required."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import (  # noqa: E402
    cropsown_intake_validation_service as checks,
)

MASTER = (["rec-1"], "fan", "2026", "SEASON_MEHER")


class Session:
    """Rows by table name; the first table named in the statement answers."""

    def __init__(self, rows):
        self.rows = rows

    async def execute(self, statement, params=None):
        sql = str(statement)
        table = next((t for t in self.rows if t in sql), None)
        hit = self.rows.get(table, [])
        return SimpleNamespace(fetchall=lambda: hit, fetchone=lambda: hit[0] if hit else None)


def harvest(rows, commodity, harvest_date="2026-12-01", land_id="L1", sync_id="INGESTED"):
    row = {"cluster_status": ["INDEPENDENT"], "land_id": land_id, "commodity": commodity,
           "season": "SEASON_MEHER", "harvest_date": harvest_date, "sync_id": sync_id}
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=MASTER)):
        asyncio.run(checks.validate_harvest_against_sowing(Session(rows), [row], "sub-1"))


def refused(rows, commodity, **kwargs):
    with pytest.raises(G2PRegistryException) as error:
        harvest(rows, commodity, **kwargs)
    return error.value.message


def sowing(land, crop, date, season="SEASON_MEHER"):
    return (land, crop, None, season, None, date, ["INDEPENDENT"], None)


SOWN = {
    "g2p_register_sowings": [sowing("L1", "CROP_TEFF", "2026-07-01"), sowing("L1", "CROP_WHEAT", "2026-07-05")],
    "g2p_register_cultivations": [("L1", "CROP_TEFF", "SEASON_MEHER", "2026-06-01")],
    "g2p_register_plannings": [("L1", "CROP_TEFF", "SEASON_MEHER", "2026-05-01")],
}


def test_a_crop_not_sown_on_the_land_is_refused():
    assert refused(SOWN, "CROP_MAIZE") == (
        "Crop 'Maize' is not recorded for Land ID 'L1' in Sowing. "
        "Harvest a crop recorded for this land (Teff, Wheat), or check the Land ID.")


def test_a_changed_crop_with_a_date_before_sowing_is_refused():
    # The reported case: another crop and a Harvest date before the Sowing date.
    assert "is not recorded for Land ID 'L1' in Sowing" in refused(SOWN, "CROP_MAIZE", harvest_date="2026-06-15")


def test_a_crop_sown_on_the_land_is_accepted_and_its_date_still_checked():
    harvest(SOWN, "CROP_WHEAT")
    # Sowing date 2026-07-01, quoted as the picker shows it
    message = refused(SOWN, "CROP_TEFF", harvest_date="2026-06-15")
    assert "must be after Sowing Date (24/10/2018)" in message
    assert message.endswith("for Land ID 'L1' and Crop 'Teff'.")


def test_without_sowing_the_crop_is_matched_against_cultivation_then_planning():
    rows = {"g2p_register_cultivations": SOWN["g2p_register_cultivations"],
            "g2p_register_plannings": [("L1", "CROP_BARLEY", "SEASON_MEHER", "2026-05-01")]}
    assert "in Cultivation. Harvest a crop recorded for this land (Teff)" in refused(rows, "CROP_BARLEY")
    harvest(rows, "CROP_TEFF")
    # A form row takes a crop any of the earlier sections holds.
    harvest(rows, "CROP_BARLEY", sync_id=None)
    assert "in Cultivation. Harvest a crop recorded for this land (Barley, Teff)" in refused(
        rows, "CROP_MAIZE", sync_id=None)
    plan_only = {"g2p_intake_form_plannings": [("L1", "CROP_BARLEY", "SEASON_MEHER", "2026-05-01")]}
    assert "in Planning" in refused(plan_only, "CROP_TEFF")


def test_the_date_message_without_sowing_names_the_crop():
    rows = {"g2p_register_cultivations": SOWN["g2p_register_cultivations"]}
    assert refused(rows, "CROP_TEFF", harvest_date="2026-05-15").endswith("for Land ID 'L1' and Crop 'Teff'.")


def test_a_land_no_earlier_section_holds_is_not_refused():
    harvest(SOWN, "CROP_MAIZE", land_id="L2")
    harvest({}, "CROP_MAIZE")


def test_another_seasons_crops_do_not_count():
    rows = {"g2p_register_sowings": [sowing("L1", "CROP_TEFF", "2026-02-01", season="SEASON_BELG")]}
    harvest(rows, "CROP_MAIZE")


@pytest.mark.parametrize("code", ["PURSLANE", "CROP_PURSLANE", "purslane", "crop_purslane"])
def test_every_form_of_the_entered_crop_code_is_named_by_its_label(code):
    assert refused(SOWN, code).startswith("Crop 'Purslane' is not recorded for Land ID 'L1' in Sowing. ")


@pytest.mark.parametrize("code, label", [
    ("FABA_BEAN", "Faba bean"), ("faba_bean", "Faba bean"), ("MARJORAM_OREGANO", "Marjoram / oregano"),
    ("Marjoram / oregano", "Marjoram / oregano"), ("", ""),
])
def test_codes_without_the_list_prefix_read_like_the_prefixed_ones(code, label):
    assert checks._crop_name(code) == label
