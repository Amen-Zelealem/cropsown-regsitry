from ifarm_datashare.models import DatashareEvent
from ifarm_datashare.registry_intake import DETAILS_BY_SHARE_ID, build_section_payloads, prepare_section_rows


def test_build_section_payloads_for_planning():
    event = DatashareEvent.from_dict(
        {
            "schema": "ifarm.datashare.farm-management.v1",
            "share_id": "planning",
            "moment": "planned",
            "event_id": "evt-1",
            "record": {
                "crop_farmer_lookup": [{"farmer_id": "FR-1", "fayda_fan_id": "1234567890123456"}],
                "cs_intake_season": [{"crop_year": "2026"}],
                "cs_planning_details": [{"land_id": "PLT-1"}],
            },
        }
    )

    sections = build_section_payloads(event)
    assert [name for name, _ in sections] == [
        "crop_farmer_lookup",
        "cs_intake_season",
        "cs_planning_details",
    ]
    lookup_rows = dict(sections)["crop_farmer_lookup"]
    assert lookup_rows[0]["fayda_id"] == "1234567890123456"


def test_build_section_payloads_for_harvesting_uses_common_season():
    event = DatashareEvent.from_dict(
        {
            "schema": "ifarm.datashare.farm-management.v1",
            "share_id": "harvesting",
            "moment": "completed",
            "event_id": "evt-2",
            "record": {
                "crop_farmer_lookup": [{"farmer_id": "FR-1"}],
                "cs_common_intake_season": [{"crop_year": "2026"}],
                "cs_harvest_details": [{"qty_harvested": 10}],
            },
        }
    )

    sections = build_section_payloads(event)
    assert [name for name, _ in sections] == [
        "crop_farmer_lookup",
        "cs_common_intake_season",
        "cs_harvest_details",
    ]


def test_prepare_section_rows_mints_root_and_link_ids():
    root_id = "root-1"
    lookup = prepare_section_rows(
        "crop_farmer_lookup",
        [{"farmer_id": "FR-1"}],
        root_id=root_id,
    )
    details = prepare_section_rows(
        "cs_planning_details",
        [{"land_id": "PLT-1"}],
        root_id=root_id,
    )
    assert lookup[0]["internal_record_id"] == root_id
    assert details[0]["link_internal_record_id"] == root_id
    assert details[0]["internal_record_id"]


def test_the_rows_of_the_four_stages_carry_the_mark_of_the_templates():
    """The registry checks a marked row as data from another system, a row without the mark as a form row."""
    for section in DETAILS_BY_SHARE_ID.values():
        for row in ({"land_id": "PLT-1"}, {"land_id": "PLT-1", "sync_id": "other"}):
            assert prepare_section_rows(section, [row], root_id="root-1")[0]["sync_id"] == "INGESTED"
    for section in ("crop_farmer_lookup", "cs_intake_season", "cs_common_intake_season", "cs_infestation_details"):
        assert "sync_id" not in prepare_section_rows(section, [{"crop_year": "2026"}], root_id="root-1")[0]
