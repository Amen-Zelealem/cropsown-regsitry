"""Land data on a form comes from the Farmer Registry or from the earlier record, never typed. So the
server accepts an empty area or location, plain words where Crop has a list, a land that changed since
the plan, and a Harvest of a land only Sowing holds. A Land ID stays required, and the limits on the
planned, sown and harvested areas stay. ODK, file and other rows, which their template marks in sync_id,
are checked as before."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")

from openg2p_registry_core.errors import G2PRegistryException  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.services import (  # noqa: E402
    cropsown_intake_validation_service as checks,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_crop_sown import (  # noqa: E402
    G2PRegisterDomainServiceCropSown,
)
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_planning import (  # noqa: E402
    G2PRegisterDomainServicePlanning,
)
from test_cross_stage_land_and_crop import CULTIVATION, HARVEST, MARK, SOWING, Session, refused, save, stage  # noqa: E402

SEASON = {"season": "SEASON_MEHER", "production_season": "SEASON_MEHER"}
FORM = {"is_plot_not_registered": False}
INDEPENDENT = {"cluster_status": ["INDEPENDENT"]}
CLUSTERED = {"cluster_status": ["CLUSTERED"], "cluster_name": "FPC", "cluster_season": "SEASON_MEHER"}
# A stage and its row; the earlier rows below are of another land and dated later.
STAGES = {
    "planning": (G2PRegisterDomainServicePlanning, {"planned_area": 2}),
    "cultivation": (CULTIVATION, {"is_planning_record_created": False, "actual_crop_area": 2,
                                  "actual_cultivation_date": "2026-06-10"}),
    "sowing": (SOWING, {**INDEPENDENT, "is_land_recorded": False, "area_sown": 2, "sowing_date": "2026-06-20"}),
    "harvest": (HARVEST, {**INDEPENDENT, "is_land_recorded": False, "area_harvested": 2,
                          "harvest_date": "2026-06-30"}),
}
def row(extra, **values):
    return {"land_id": "L1", "commodity": "faba_bean", **SEASON, **FORM, **extra, **values}


@pytest.mark.parametrize("name", STAGES)
@pytest.mark.parametrize("land_id", ["", None])
def test_a_land_id_stays_required(name, land_id):
    service, extra = STAGES[name]
    assert "Land ID is required" in refused(service, [row(extra, land_id=land_id)], Session())
    if name in ("sowing", "harvest"):
        clustered = row({**extra, **CLUSTERED}, cluster_land_id=land_id)
        assert "Land ID (cluster) is required" in refused(service, [clustered], Session())


@pytest.mark.parametrize("name, message", [("planning", "Enter Total land area first"),
                                           ("cultivation", "Enter Total land area first")])
def test_rows_of_odk_and_files_keep_the_checks_a_form_row_no_longer_has(name, message):
    service, extra = STAGES[name]
    save(service, [row(extra)], Session())
    assert message in refused(service, [row(extra, **MARK)], Session())
    places = [row(extra, land_area=9, commodity=crop, kebele=kebele)
              for crop, kebele in (("faba_bean", "ET04040101"), ("teff", "Example kebele"))]
    save(service, places, Session())
    assert "A Land ID has one location" in refused(
        service, [{**place, **MARK} for place in places], Session())


@pytest.mark.parametrize("name", ["cultivation", "sowing", "harvest"])
def test_a_total_area_other_than_the_earlier_one_is_refused_only_from_odk_and_files(name):
    service, extra = STAGES[name]
    earlier = [{"land_id": "L1", **SEASON, "commodity": "faba_bean", "land_area": 9}]
    session = Session(plannings=earlier, cultivations=earlier, sowings=earlier)
    save(service, [row(extra, land_area=10)], session)
    assert "is not the Total land area" in refused(
        service, [row(extra, land_area=10, **MARK)], session)


# What the Farmer Registry often holds: no region, zone or woreda, a kebele name, words for soil and ownership.
WORDS = {"region": None, "zone": "", "woreda": None, "kebele": "Example kebele", "soil_fertility_type": "Fairly good",
         "ownership_type": "Family land", "latitude": None, "longitude": None}


@pytest.mark.parametrize("name", STAGES)
@pytest.mark.parametrize("land_area", [None, "", 5])
def test_land_values_as_the_farmer_registry_has_them_are_accepted_and_kept(name, land_area):
    service, extra = STAGES[name]
    earlier = [{"land_id": "L1", **SEASON, "commodity": "faba_bean", "land_area": 9, "region": "ET04",
                "kebele": "ET04040101", "soil_fertility_type": "SF_HIGH"}]
    record = row(extra, land_id="L1", land_area=land_area, **WORDS)
    save(service, [record], Session(plannings=earlier, cultivations=earlier, sowings=earlier))
    assert {key: record[key] for key in WORDS} == WORDS


@pytest.mark.parametrize("name", STAGES)
@pytest.mark.parametrize("own", [None, ""])
@pytest.mark.parametrize("before", [None, 0])
@pytest.mark.parametrize("answer", [True, False, None])
def test_a_land_without_a_total_area_soil_or_ownership_sets_no_limit(name, own, before, answer):
    service, extra = STAGES[name]
    extra = {key: answer if key.startswith("is_") else value for key, value in extra.items()}
    earlier = [{"land_id": "L1", **SEASON, "commodity": crop, "land_area": before} for crop in ("faba_bean", "teff")]
    rows = [row(extra, land_id="L1", commodity=crop, land_area=own, soil_fertility_type=None, ownership_type="",
                is_plot_not_registered=False) for crop in ("faba_bean", "teff")]
    save(service, rows, Session(plannings=earlier, cultivations=earlier, sowings=earlier))
    assert [r["land_area"] or None for r in rows] == [None, None]


@pytest.mark.parametrize("name", STAGES)
def test_one_land_id_may_come_with_two_locations(name):
    service, extra = STAGES[name]
    save(service, [row(extra, land_id="L1", land_area=9, region="ET04", kebele="ET04040101"),
                   row(extra, land_id="L1", land_area=9, commodity="teff", region="ET07", kebele="Example kebele")],
         Session())


@pytest.mark.parametrize("field, listed", [("soil_fertility_type", "SOIL_FERTILITY"), ("ownership_type", "LAND_OWNERSHIP_TYPE")])
def test_the_master_data_check_lets_land_words_pass_and_still_refuses_other_codes(field, listed, monkeypatch):
    from openg2p_fastapi_common.context import component_registry
    from openg2p_registry_core.services import g2p_attribute_value_validator as validation

    from openg2p_registry_cropsown_extension.register_domain.services import field_rules
    from openg2p_registry_cropsown_extension.register_domain.services.attribute_messages import (
        install_attribute_messages,
    )

    monkeypatch.setattr(validation, "_config", SimpleNamespace(validate_attribute_values=True))
    monkeypatch.setattr(validation.G2PAttributeValueValidator, "_load",
                        AsyncMock(return_value={listed: {"LISTED"}, "CROP_COMMODITY": {"CROP_TEFF"}}))
    monkeypatch.setattr(field_rules, "_translations", AsyncMock(return_value={}))
    registered = component_registry[:]
    try:
        validator = install_attribute_messages()
        fields = {field: listed, "commodity": "CROP_COMMODITY"}
        asyncio.run(validator.validate_records([{field: "Any word", "commodity": "CROP_TEFF"}], field_map=fields))
        with pytest.raises(G2PRegistryException) as error:
            asyncio.run(validator.validate_records([{field: "Any word", "commodity": "NOPE"}], field_map=fields))
        assert error.value.message == "Crop: choose a crop from the list."
        with pytest.raises(G2PRegistryException) as error:  # it describes the crop, not the land
            asyncio.run(validator.validate_records([{"plot_category": "Any word"}],
                                                   field_map={"plot_category": listed}))
        assert error.value.message.endswith(": choose a category from the list.")
    finally:
        component_registry[:] = registered


SOWN_ONLY = {"sowings": [stage(5, sowing_date="2026-06-01")]}
HARVEST_YES = {**INDEPENDENT, **FORM, "is_land_recorded": True, "harvest_date": "2026-10-18"}


def test_harvest_accepts_a_land_and_crop_that_only_sowing_holds():
    for land_area in (5, None):
        save(HARVEST, [stage(land_area, **HARVEST_YES, area_harvested=5)], Session(**SOWN_ONLY))
    assert "Area harvested (6 hectares) cannot be more than Total land area (5 hectares) in Sowing" in refused(
        HARVEST, [stage(None, **HARVEST_YES, area_harvested=6)], Session(**SOWN_ONLY))


@pytest.mark.parametrize("name", ["cultivation", "sowing", "harvest"])
def test_a_no_on_the_form_accepts_a_crop_that_has_no_plan_on_a_planned_land(name):
    service, extra = STAGES[name]
    earlier = Session(**{table: [stage(5)] for table in ("plannings", "cultivations", "sowings")})
    record = {**extra, **FORM, "season": "SEASON_MEHER"}
    save(service, [stage(5, "teff", **record)], earlier)
    if name != "cultivation":
        for other in (MARK, {"is_land_recorded": True}):
            assert "is not recorded for Land ID" in refused(service, [stage(5, "teff", **{**record, **other})], earlier)


def test_sowing_is_not_an_earlier_record_of_itself():
    sowing = {**INDEPENDENT, "is_land_recorded": True, "area_sown": 1, "sowing_date": "2026-06-01"}
    assert "No planning or cultivation record found for Land ID '9657'" in refused(
        SOWING, [stage(5, **sowing)], Session(**SOWN_ONLY))


MASTER = (["rec-1"], "fan", "2026", "SEASON_MEHER")


def recorded(record, session, **kwargs):
    with patch.object(checks, "get_master_records_for_submission", new=AsyncMock(return_value=MASTER)):
        asyncio.run(checks.validate_land_recorded({"submission_id": "sub-1", **record}, session, **kwargs))


def test_a_clustered_harvest_finds_the_sowing_by_its_cluster_land_id():
    queries = []

    class Asked:
        async def execute(self, statement, params=None):
            queries.append(str(statement))
            found = (4,) if "g2p_register_sowings" in queries[-1] else None
            return SimpleNamespace(first=lambda: found)

    record = {"is_cluster_land_recorded": True, "cluster_land_id": "C1", "cluster_area_harvested": 4}
    recorded(record, Asked(), harvest=True)
    assert "TRIM(cluster_land_id) = :land" in next(q for q in queries if "_sowings" in q)
    with pytest.raises(G2PRegistryException) as error:
        recorded(record, Asked())
    assert "No cluster planning or cultivation cluster record found" in error.value.message


@pytest.mark.parametrize("answer", [True, None])
def test_sowing_accepts_a_crop_only_planning_holds_on_a_land_cultivated_with_another(answer):
    sowing = {**STAGES["sowing"][1], **FORM, "is_land_recorded": answer}
    save(SOWING, [stage(30, "teff", **sowing)], Session(cultivations=[stage(30)], plannings=[stage(30, "teff")]))


def test_a_land_that_grew_since_the_plan_is_limited_by_its_own_total_area():
    planned, sowing = {"plannings": [stage(2)]}, {**STAGES["sowing"][1], **FORM}
    for answer in (True, False):
        row_ = {**sowing, "is_land_recorded": answer}
        save(SOWING, [stage(3, **{**row_, "area_sown": 3})], Session(**planned))
        assert "cannot be more than Total land area (3 hectares)" in refused(
            SOWING, [stage(3, **{**row_, "area_sown": 3.5})], Session(**planned))
    # Two crops of the land together: the largest total area counts.
    both = {**sowing, "is_land_recorded": True, "area_sown": 1.5}
    save(SOWING, [stage(2, **both), stage(3, "teff", **both)], Session(**planned))
    assert "cannot be more than Total land area (2 hectares) in Planning" in refused(
        SOWING, [stage(None, **both, **MARK), stage(None, "teff", **both, **MARK)], Session(**planned))


def test_a_form_row_may_have_a_larger_cluster_total_than_the_earlier_cluster():
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(first=lambda: (2,))))

    def check(total, sown, **values):
        recorded({"is_cluster_land_recorded": True, "cluster_land_id": "C1", "cluster_area_hectare": total,
                  "cluster_area_sown": sown, **values}, session)

    check(5, 4, **FORM)
    for total, sown, values in ((5, 4, MARK), (5, 5.5, FORM), (2, 3, FORM)):
        with pytest.raises(G2PRegistryException):
            check(total, sown, **values)


@pytest.mark.parametrize("name, method, field", [
    ("planning", "_validate_cumulative_planned_area", "planned_area"),
    ("cultivation", "_validate_cumulative_actual_crop_area", "actual_crop_area")])
@pytest.mark.parametrize("order", [1, -1])
def test_rows_of_one_land_are_added_up_against_its_largest_total_area(name, method, field, order):
    check = getattr(STAGES[name][0](), method)
    rows = [{"land_id": "L1", "land_area": 2, field: 1.5}, {"land_id": "L1", "land_area": 3, field: 1.4}][::order]
    check(rows)
    marked = [{**row, **MARK} for row in rows]
    if order == 1:  # an ODK or file row: the first total area counts, as before
        with pytest.raises(G2PRegistryException):
            check(marked)
    else:
        check(marked)
    with pytest.raises(G2PRegistryException):
        check([*rows, {"land_id": "L1", "land_area": None, field: 1}])


def test_approval_adds_the_areas_of_one_land_up_against_its_largest_total_area():
    def approve(planned, areas=(2, 3)):
        rows = [SimpleNamespace(land_id="L1", land_area=area, planned_area=used, actual_crop_area=None, area_sown=None)
                for area, used in zip(areas, (1.5, planned))]
        found = SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: rows))
        asyncio.run(G2PRegisterDomainServiceCropSown()._check_crop_area_within_plot(
            SimpleNamespace(internal_record_id="rec-1"), SimpleNamespace(execute=AsyncMock(return_value=found))))

    approve(1.4)
    approve(9, (None, None))  # no area, no limit
    with pytest.raises(G2PRegistryException):
        approve(1.6)
