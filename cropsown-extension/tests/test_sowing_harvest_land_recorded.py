"""Sowing and Harvest rows ask whether the land is already recorded (web form only, for now)."""
def test_each_status_gets_its_own_question_and_land_fields():
    for section_id in ("cropsown_sowing_details_section_01", "cropsown_harvest_details_section_01"):
        columns = {w["column-key"]: w for w in widgets(sections()[section_id]) if "column-key" in w}
        for key in ("is_land_recorded", "is_cluster_land_recorded"):
            assert columns[key]["widget-label"] == "Is planning record created?", (section_id, key)
            assert not columns[key].get("widget-required")
        for key in ("plot_category", "land_area", "region", "kebele", "cluster_region", "cluster_longitude"):
            assert key in columns and not columns[key].get("widget-required"), (section_id, key)
        assert columns["cluster_woreda"]["oan-parent-column"] == "cluster_zone", section_id


def test_sowing_and_harvest_records_store_the_answers_and_land_fields():
    from openg2p_registry_cropsown_extension.register_domain.models.harvest import G2PRegisterHarvest
    from openg2p_registry_cropsown_extension.register_domain.models.sowing import G2PRegisterSowing
    for model in (G2PRegisterSowing, G2PRegisterHarvest):
        columns = model.__table__.columns
        for key in ("is_land_recorded", "is_cluster_land_recorded", "plot_category", "land_area", "region",
                    "kebele", "latitude", "cluster_region", "cluster_sub_kebele", "cluster_longitude"):
            assert key in columns, (model.__name__, key)


import asyncio  # noqa: E402
from types import SimpleNamespace  # noqa: E402
from unittest.mock import AsyncMock, patch  # noqa: E402

import pytest  # noqa: E402
from seed_rows import sections, widgets


class Session:
    """Answers "SELECT 1 ... FROM <table>": a hit when the table is listed."""

    def __init__(self, *tables):
        self.tables, self.calls = tables, []

    async def execute(self, statement, params=None):
        sql = str(statement)
        self.calls.append(sql)
        hit = any(f" {t} " in sql for t in self.tables)
        return SimpleNamespace(first=lambda: (1,) if hit else None)


def check(record, session):
    pytest.importorskip("openg2p_registry_core")
    from openg2p_registry_cropsown_extension.register_domain.services import cropsown_intake_validation_service as v
    with patch.object(v, "get_master_records_for_submission",
                      new=AsyncMock(return_value=(["rec-1"], "fan", "2026", "SEASON_MEHER"))):
        asyncio.run(v.validate_land_recorded({"submission_id": "sub-1", **record}, session))


def test_yes_passes_when_planning_or_cultivation_has_the_land():
    for table in ("g2p_intake_form_plannings", "g2p_intake_form_cultivations", "g2p_register_plannings",
                  "g2p_register_cultivations"):
        check({"is_land_recorded": True, "land_id": "56"}, Session(table))


def test_yes_is_refused_when_neither_has_the_land():
    from openg2p_registry_core.errors import G2PRegistryException
    with pytest.raises(G2PRegistryException) as error:
        check({"is_land_recorded": True, "land_id": "56"}, Session())
    assert "No planning or cultivation record found for Land ID '56'" in error.value.message


def test_clustered_yes_is_checked_against_cluster_and_cultivation_cluster():
    from openg2p_registry_core.errors import G2PRegistryException
    check({"is_cluster_land_recorded": True, "cluster_land_id": "C1"}, Session("g2p_register_clusters"))
    check({"is_cluster_land_recorded": True, "cluster_land_id": "C1"}, Session("g2p_intake_form_cultivation_clusters"))
    with pytest.raises(G2PRegistryException) as error:
        check({"is_cluster_land_recorded": True, "cluster_land_id": "C1"}, Session("g2p_register_plannings"))
    assert "No cluster planning or cultivation cluster record found for Land ID (cluster) 'C1'" in error.value.message


def test_no_or_no_answer_is_never_checked():
    for answer in (False, None):
        session = Session()
        check({"is_land_recorded": answer, "land_id": "56", "is_cluster_land_recorded": answer,
               "cluster_land_id": "C1"}, session)
        assert session.calls == []
