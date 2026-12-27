"""The parts of the four Crop forms work together: a row the form's columns filled goes through the server's
checks, and an ODK form keeps its checks while the Enumeration tab shows who sent it.

test/filled-rows.test.mjs fills the rows of fixtures/filled_rows.json from the real columns, so both sides are
tested with the same rows."""
import json
from pathlib import Path

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_cropsown_extension import required_fields  # noqa: E402
from openg2p_registry_cropsown_extension.register_domain.services.attribute_messages import field_label  # noqa: E402
from openg2p_registry_cropsown_extension.register_domain.services.field_rules import clean_records  # noqa: E402
from seed_rows import rows as seeded, translations, widgets  # noqa: E402
from test_cross_stage_land_and_crop import Session, odk, refused, save  # noqa: E402
from test_enumeration_tab import TAB, bound, table  # noqa: E402
from test_land_checks_follow_farmer_registry import STAGES  # noqa: E402

FILLED = json.loads((Path(__file__).parent / "fixtures/filled_rows.json").read_text(encoding="utf-8"))
SECTIONS = {r["section_mnemonic"]: json.loads(r["section_ui_schema"]) for r in seeded("g2p_register_sections")
            if r.get("section_ui_schema")}
QUESTION = {"cultivation": "is_planning_record_created", "sowing": "is_land_recorded", "harvest": "is_land_recorded"}
# What the user types.
TYPED = {
    "planning": {"season": "SEASON_MEHER", "planned_area": 2, "planned_date": "2026-05-20"},
    "cultivation": {"season": "SEASON_MEHER", "actual_crop_area": 2, "actual_cultivation_date": "2026-06-10"},
    "sowing": {"season": "SEASON_MEHER", "area_sown": 2, "sowing_date": "2026-06-20"},
    "harvest": {"area_harvested": 2, "qty_harvested": 8, "harvest_date": "2026-10-20"},
}
CLUSTER_TYPED = {
    "sowing": {"cluster_season": "SEASON_MEHER", "cluster_area_hectare": 20, "cluster_area_sown": 4},
    "harvest": {"cluster_harvest_date": "2026-10-20", "cluster_area_harvested": 4, "cluster_qty_harvested": 9},
}
WITH_EARLIER = list(QUESTION)


def earlier():
    """The approved rows the earlier records of the fixture are."""
    single, clustered = FILLED["earlier"]["independent"], FILLED["earlier"]["clustered"]
    return Session(plannings=single["planning"], cultivations=single["cultivation"],
                   sowings=single["sowing"] + clustered["sowing"], clusters=clustered["planning"],
                   cultivation_clusters=clustered["cultivation"])


def filled(stage, crop=None, **more):
    """A row of single land: with a crop's earlier record, or with the land of the Farmer Registry."""
    part = FILLED["filled"][stage]["independent"]
    row = {**TYPED[stage], **(part["earlier"][crop] if crop else {**part["land"], "commodity": "faba_bean"}), **more}
    if stage in QUESTION:
        row[QUESTION[stage]] = bool(crop)
    if stage in CLUSTER_TYPED:
        row["cluster_status"] = ["INDEPENDENT"]
    return row


def clustered(stage, yes, **more):
    """A row of clustered land only: it has no crop, date or area of a single land."""
    part = FILLED["filled"][stage]["clustered"]
    return {**CLUSTER_TYPED[stage], "cluster_name": "Made-up cluster", "cluster_status": ["CLUSTERED"],
            **(part["earlier"]["ALL"] if yes else part["land"]), "is_cluster_land_recorded": yes, **more}


def accepted(stage, records, session):
    """The checks a saved row goes through: required fields, field formats, then the stage's own."""
    schema = SECTIONS[f"cs_{stage}_details"]
    columns = required_fields.table_of(schema)["widget-data-columns"]
    for record in records:  # nothing the form would not show
        assert set(record) <= {c["column-key"] for c in columns if required_fields.widget_state(c, record)[0]}
    assert required_fields.section_problems(schema, True, records, {}) == []
    assert clean_records(records) == []
    save(STAGES[stage][0], records, session)


@pytest.mark.parametrize("stage", STAGES)
def test_a_land_of_the_farmer_registry_fills_a_row_the_server_accepts(stage):
    accepted(stage, [filled(stage)], Session())


@pytest.mark.parametrize("stage", WITH_EARLIER)
@pytest.mark.parametrize("crop", ["FABA_BEAN", "TEFF"])
def test_an_earlier_record_fills_a_row_the_server_accepts(stage, crop):
    accepted(stage, [filled(stage, crop)], earlier())


@pytest.mark.parametrize("stage", WITH_EARLIER)
def test_two_crops_of_one_land_are_accepted_together_and_keep_their_own_crop(stage):
    records = [filled(stage, "FABA_BEAN"), filled(stage, "TEFF")]
    accepted(stage, records, earlier())
    assert [(r["land_id"], r["commodity"]) for r in records] == [("LAND-1", "faba_bean"), ("LAND-1", "teff")]


@pytest.mark.parametrize("stage, area", [("planning", "planned_area"), ("cultivation", "actual_crop_area"),
                                         ("sowing", "area_sown")])
def test_two_crops_of_one_land_together_stay_within_its_area(stage, area):
    records = [filled(stage, **{area: 3}), filled(stage, commodity="teff", **{area: 3})]
    assert "5 hectares" in refused(STAGES[stage][0], records, Session())


@pytest.mark.parametrize("stage", CLUSTER_TYPED)
@pytest.mark.parametrize("yes", [True, False])
def test_a_clustered_land_fills_a_row_the_server_accepts(stage, yes):
    accepted(stage, [clustered(stage, yes)], earlier() if yes else Session())


@pytest.mark.parametrize("stage", CLUSTER_TYPED)
def test_a_row_of_a_single_and_a_clustered_land_is_accepted(stage):
    both = {**clustered(stage, True), **filled(stage, "TEFF"), "cluster_status": ["CLUSTERED", "INDEPENDENT"]}
    accepted(stage, [both], earlier())


@pytest.mark.parametrize("stage", CLUSTER_TYPED)
def test_a_clustered_land_no_earlier_stage_holds_is_refused_with_yes(stage):
    assert "record found" in refused(STAGES[stage][0], [clustered(stage, True, cluster_land_id="CLUSTER-9")], earlier())


@pytest.mark.parametrize("stage, asked", [("cultivation", "approved plan"), ("sowing", "earlier record"),
                                          ("harvest", "earlier record")])
def test_a_yes_without_an_earlier_record_names_the_question_the_form_asks(stage, asked):
    [question] = [c for c in widgets(SECTIONS[f"cs_{stage}_details"]) if c.get("column-key") == QUESTION[stage]]
    assert translations()[question["widget-label"]] == f"Is there an {asked}?"
    message = refused(STAGES[stage][0], [filled(stage, "TEFF")], Session())
    assert message.endswith(f"or choose No for the question about an {asked}.")


@pytest.mark.parametrize("stage", STAGES)
def test_a_refused_crop_life_cycle_is_named_as_on_the_form(stage):
    [column] = [c for c in widgets(SECTIONS[f"cs_{stage}_details"]) if c.get("column-key") == "plot_category"]
    assert field_label("plot_category")[0] == translations()[column["widget-label"]] == "Crop life cycle"


@pytest.mark.parametrize("stage", ["planning", "cultivation"])
def test_a_crop_without_a_variety_goes_through_with_it_empty(stage):
    columns = [c["column-key"] for c in widgets(SECTIONS[f"cs_{stage}_details"]) if "column-key" in c]
    assert "seed_variety" in columns
    for empty in ({}, {"seed_variety": None}, {"seed_variety": ""}):
        accepted(stage, [filled(stage, **empty)], Session())


SENDER = "Abebe Kebede"
SENT = {"__system": {"submissionDate": "2026-10-20T08:00:00Z", "submitterName": SENDER}}
LAND = {"land_info_id": "LAND-1", "land_area": 5}
WINDOW = {"start_month": 6, "start_day": 1, "end_month": 11, "end_day": 30}


def sent(stage, **land):
    """The rows of an ODK form of the stage, as its template writes them."""
    own = {**LAND, **land}
    return odk(f"cs_{stage}_details", **SENT, **{
        "planning": {"planning": [{**own, "crop_name_id": "faba_bean", "season_id": "SEASON_MEHER", **WINDOW}]},
        "cultivation": {"cult_land_prep": [{**own, "is_planning_record_created": "yes", "crop_name_id": "faba_bean",
                                            "crop_actual_inputs": {"actual_crop_area": 2}, **WINDOW}]},
        "sowing": {"sowing_details": [{"cluster_status_ids": "independent", "independant_details": {
            **own, "is_land_recorded": "yes", "crop_name_id": "faba_bean", "area_sown": 2,
            "sowing_date_gc": "2026-10-10"}}]},
        "harvest": {"harvesting": [{"cluster_status_ids": "independent", "independant_details": {
            **own, "is_land_recorded": "yes", "actual_crop_name": "faba_bean", "independent_area_harvested": 2,
            "independent_harvest_date": "2026-10-18", "independent_qty_harvested": 8}}]},
    }[stage])


@pytest.mark.parametrize("stage", STAGES)
def test_an_odk_form_shows_its_sender_on_the_enumeration_tab(stage):
    [row] = sent(stage)
    save(STAGES[stage][0], [row], earlier())
    register = {r["section_mnemonic"]: r["section_register_id"] for r in seeded("g2p_register_sections")}
    [section] = [s for s in bound(TAB) if s["section_register_id"] == register[f"cs_{stage}_details"]]
    shown = {c["widget-label"]: row.get(c["column-key"]) for c in table(section)["widget-data-columns"]}
    assert (shown["Collected by"], shown["Land ID"]) == (SENDER, "LAND-1")
    assert shown["Crop"]


@pytest.mark.parametrize("stage", WITH_EARLIER)
def test_an_odk_row_keeps_the_check_a_form_row_no_longer_has(stage):
    """The sender is filled in and the total area still has to be the earlier one."""
    assert "is not the Total land area" in refused(STAGES[stage][0], sent(stage, land_area=4), earlier())
    accepted(stage, [filled(stage, "FABA_BEAN", land_area=4)], earlier())
