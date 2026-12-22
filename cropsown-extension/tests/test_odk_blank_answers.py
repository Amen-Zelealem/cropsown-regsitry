"""A blank ODK answer is stored blank, never as a made-up value; a blank answer the registry
requires refuses the submission and names the field. 0 stays 0."""
import importlib
import json
import os
from pathlib import Path

import pytest
from jinja2 import Environment

PACKAGE = os.environ.get('REGISTRY_EXTENSION_MODULE', 'openg2p_registry_cropsown_extension')
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent

pytestmark = pytest.mark.skipif('cropsown' not in PACKAGE, reason='crop transform')

HEADER = {'crop_year': '2026', 'production_season': 'SEASON_MEHER'}


def render(header=HEADER, **data):
    template = (ROOT / 'templates' / 'odk_to_crop_intake.j2').read_text(encoding='utf-8')
    base = {'farmer_identity': {'farmer_id': 'FR-0000000001'}, 'production_season_info': header,
            '__system': {'submissionDate': '2026-11-11T08:00:00Z'}}
    return json.loads(Environment().from_string(template).render(expanded={**base, **data}))


def stage(name, row, header=HEADER):
    return render(header, **{name: [row]})


def independent(**answers):
    return {'cluster_status_ids': 'independent', 'independant_details': answers}


SOWN = independent(sowing_date_gc='2026-11-01')
HARVEST = independent(independent_harvest_date='2026-11-01', independent_qty_harvested=8)
CLUSTER = {'cluster_gps': None, 'cluster_area_hectare': 0}


def blank(row, *fields):
    assert {field: row[field] for field in fields} == dict.fromkeys(fields)


def test_blank_planning_answers_stay_blank():
    out = stage('planning', {'land_info_id': 'L1', 'cluster_information': CLUSTER})
    blank(out['cs_planning_details'][0], 'land_area', 'start_month', 'end_day', 'growth_duration_days', 'expected_yield',
          'planned_seed_qty', 'planned_fertilizer_qty', 'planned_labor', 'is_plot_not_registered')
    assert out['cs_planning_details'][0]['planned_date'] == ''
    cluster = out['cs_cluster_details'][0]
    blank(cluster, 'cluster_area_timad', 'cluster_area_hectare', 'cluster_plan', 'collected_land', 'collected_quintal',
          'collected_by_combiner', 'number_of_smallholders', 'start_month')
    assert (cluster['latitude'], cluster['longitude'], cluster['gps_location']) == ('', '', '')


def test_blank_cultivation_answers_stay_blank():
    out = stage('cult_land_prep', {'land_info_id': 'L1', 'cluster_information': CLUSTER})
    row = out['cs_cultivation_details'][0]
    blank(row, 'land_area', 'actual_growth_duration_days', 'actual_yield', 'actual_seed_qty', 'actual_fertilizer_qty',
          'start_month', 'is_plot_not_registered')
    assert row['actual_cultivation_date'] == ''
    blank(out['cs_cultivation_cluster_details'][0], 'cluster_area_hectare', 'collected_land', 'number_of_smallholders')


def test_blank_sowing_and_harvest_answers_stay_blank():
    sown = render(sowing_details=[SOWN], infestation_incidents=[{'infestation_type_ids': 'pest'}])
    blank(sown['cs_sowing_details'][0], 'area_sown', 'fertilizer_qty')
    assert sown['cs_infestation_details'][0]['observation_date'] == ''
    harvest = stage('harvesting', HARVEST)['cs_harvest_details'][0]
    blank(harvest, 'area_harvested', 'post_harvest_loss_pct', 'qty_stored', 'qty_sold')
    assert (harvest['crop_maturity_status'], harvest['cluster_crop_maturity_status']) == ('', '')


def test_a_typed_zero_stays_zero():
    row = stage('planning', {'land_area': 0, 'crop_planned_inputs': {'crop_growth_duration': 0, 'crop_expected': 0},
                             'cluster_information': {'cluster_area_timad': 0, 'cluster_area_hectare': 0}})
    plan, cluster = row['cs_planning_details'][0], row['cs_cluster_details'][0]
    assert (plan['land_area'], plan['growth_duration_days'], plan['expected_yield'], cluster['cluster_area_hectare']) == (0, 0, 0, 0)


def test_a_cluster_answer_does_not_fill_a_blank_independent_one():
    cluster = {'cluster_area_sown': 5, 'cluster_area_harvested': 5, 'cluster_qty_stored': 2, 'cluster_qty_sold': 1}
    sown = stage('sowing_details', {**SOWN, 'cluster_status_ids': 'clustered independent', 'clustered_details': cluster})
    blank(sown['cs_sowing_details'][0], 'area_sown')
    harvest = stage('harvesting', {**HARVEST, 'cluster_status_ids': 'clustered independent', 'clustered_details': cluster})
    blank(harvest['cs_harvest_details'][0], 'area_harvested', 'qty_stored', 'qty_sold')


@pytest.mark.parametrize('name', ['planning', 'cult_land_prep', 'sowing_details', 'harvesting'])
@pytest.mark.parametrize('field,message', [('crop_year', 'Crop year is required'),
                                           ('production_season', 'Production season is required')])
def test_a_blank_year_or_season_is_refused(name, field, message):
    with pytest.raises(Exception, match=f'^{message}$'):
        stage(name, {}, {**HEADER, field: ''})


@pytest.mark.parametrize('name,row,message', [
    ('sowing_details', independent(), 'Sowing date is required'),
    ('harvesting', independent(independent_qty_harvested=8), 'Harvest date is required'),
    ('harvesting', independent(independent_harvest_date='2026-11-01'), 'Quantity harvested is required'),
])
def test_a_blank_required_answer_is_refused(name, row, message):
    with pytest.raises(Exception, match=f'^{message}$'):
        stage(name, row)


@pytest.mark.parametrize('name', ['sowing_details', 'harvesting'])
def test_a_clustered_row_is_not_asked_the_independent_answers(name):
    stage(name, {'cluster_status_ids': 'clustered'})


def cultivated(date):
    return stage('cult_land_prep', {'land_info_id': 'L1', 'start_gc': '2026-06-01', 'crop_details': {'collected_gc': date}})


def test_an_entered_date_is_kept_and_a_future_cultivation_date_is_refused():
    assert cultivated('2026-11-11')['cs_cultivation_details'][0]['actual_cultivation_date'] == '2026-11-11'
    with pytest.raises(Exception, match='^Actual cultivation date cannot be in the future$'):
        cultivated('2026-11-12')
    plan = stage('planning', {'land_info_id': 'L1', 'start_gc': '2026-06-01', 'crop_details': {'collected_gc': '2027-01-05'}})
    assert plan['cs_planning_details'][0]['planned_date'] == '2027-01-05'


def harvest_with(**answers):
    row = independent(independent_harvest_date='2026-11-01', independent_qty_harvested=0.3, **answers)
    return stage('harvesting', row)['cs_harvest_details'][0]


@pytest.mark.parametrize('answers', [{}, {'independent_qty_stored': 0.1, 'independent_qty_sold': 0.2},
                                     {'independent_post_harvest_loss_pct': 100, 'independent_qty_sold': 0.3}])
def test_harvest_answers_that_fit_are_kept_as_entered(answers):
    row = harvest_with(**answers)
    assert all(row[name.removeprefix('independent_')] == value for name, value in answers.items())


@pytest.mark.parametrize('answers,message', [
    ({'independent_post_harvest_loss_pct': 101}, r'Post-harvest loss \(%\) must be between 0 and 100'),
    ({'independent_post_harvest_loss_pct': -1}, r'Post-harvest loss \(%\) must be between 0 and 100'),
    ({'independent_qty_stored': 1}, 'Quantity stored plus quantity sold must not be more than the quantity harvested'),
    ({'independent_qty_stored': 0.2, 'independent_qty_sold': 0.2},
     'Quantity stored plus quantity sold must not be more than the quantity harvested'),
])
def test_harvest_answers_that_do_not_fit_are_refused(answers, message):
    with pytest.raises(Exception, match=f'^{message}$'):
        harvest_with(**answers)
