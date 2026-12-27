"""Every answer of a Clustered or Independent ODK submission reaches the register, and the side
that is not ticked, or a blank answer, stays empty."""
import importlib
import json
import os
from pathlib import Path

import pytest
from jinja2 import Environment
from seed_rows import sections, widgets

PACKAGE = os.environ.get('REGISTRY_EXTENSION_MODULE', 'openg2p_registry_cropsown_extension')
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent

pytestmark = pytest.mark.skipif('cropsown' not in PACKAGE, reason='crop transform')


def render(**data):
    template = (ROOT / 'templates' / 'odk_to_crop_intake.j2').read_text(encoding='utf-8')
    base = {'farmer_identity': {'farmer_id': 'FR-0000000001', 'fayda_id': '0000123456789012'},
            'production_season_info': {'crop_year': '2026', 'production_season': 'meher'},
            '__system': {'submissionDate': '2026-12-19T11:44:47Z'}}
    return json.loads(Environment().from_string(template).render(expanded={**base, **data}))


def picked(row, *keys):
    return tuple(row[key] for key in keys)


@pytest.mark.parametrize(('stage', 'section', 'clusters'), [
    ('planning', 'cs_planning_details', 'cs_cluster_details'),
    ('cult_land_prep', 'cs_cultivation_details', 'cs_cultivation_cluster_details'),
])
def test_planning_and_cultivation_keep_independent_and_clustered_answers(stage, section, clusters):
    # these two forms ask clusters in their own repeat inside the row
    cluster = {'cluster_land_info_id': 'C1', 'cluster_name': 'FPC', 'cluster_area_hectare': 4}
    sent = render(**{stage: [{'land_info_id': 'L1', 'cluster_information': [cluster]}]})
    assert sent[section][0]['land_id'] == 'L1'
    assert picked(sent[clusters][0], 'land_id', 'cluster_name', 'cluster_area_hectare') == ('C1', 'FPC', 4.0)


def sowing(status, **groups):
    return render(sowing_details=[{'cluster_status_ids': status, **groups}])['cs_sowing_details'][0]


def test_clustered_sowing():
    row = sowing('clustered', clustered_details={
        'cluster_land_info_id': 'C1', 'cluster_name': 'FPC', 'cluster_area_hectare': 4, 'cluster_area_sown': 2})
    assert picked(row, 'cluster_land_id', 'cluster_name', 'cluster_area_hectare', 'cluster_area_sown') == (
        'C1', 'FPC', 4.0, 2.0)
    assert picked(row, 'land_id', 'area_sown', 'sowing_date') == ('', None, '')


def test_independent_sowing():
    row = sowing('independent', independant_details={
        'land_info_id': 'L1', 'crop_name_id': 'CROP_TEFF', 'area_sown': 1, 'sowing_date_gc': '2026-07-01'})
    assert picked(row, 'land_id', 'commodity', 'area_sown', 'sowing_date') == ('L1', 'teff', 1.0, '2026-07-01')
    assert picked(row, 'cluster_land_id', 'cluster_area_sown', 'cluster_area_hectare') == ('', None, None)


def harvest(status, **groups):
    return render(harvesting=[{'cluster_status_ids': status, **groups}])['cs_harvest_details'][0]


INDEPENDENT_VALUES = ('area_harvested', 'qty_harvested', 'post_harvest_loss_pct', 'qty_stored', 'qty_sold')
CLUSTER_VALUES = tuple('cluster_' + name for name in INDEPENDENT_VALUES)


def test_clustered_harvest():
    row = harvest('clustered', clustered_details={
        'cluster_land_info_id': 'TEST-768-B', 'cluster_fpc_name': 'TEST', 'cluster_harvest_date': '2026-12-01',
        'cluster_area_harvested': 1, 'cluster_qty_harvested': 5, 'cluster_post_harvest_loss_pct': 1,
        'cluster_qty_stored': 1, 'cluster_qty_sold': 1})
    assert picked(row, 'cluster_land_id', 'cluster_name', 'cluster_harvest_date') == ('TEST-768-B', 'TEST', '2026-12-01')
    assert picked(row, *CLUSTER_VALUES) == (1.0, 5.0, 1.0, 1.0, 1.0)
    assert picked(row, *INDEPENDENT_VALUES) == (None,) * 5
    assert picked(row, 'land_id', 'harvest_date') == ('', '')


def test_a_blank_cluster_answer_is_no_value():
    row = harvest('clustered', clustered_details={'cluster_land_info_id': 'C1', 'cluster_harvest_date': None})
    assert row['cluster_harvest_date'] == ''  # not the day the form was received
    assert picked(row, *CLUSTER_VALUES) == (None,) * 5


def test_independent_harvest():
    row = harvest('independent', independant_details={
        'land_info_id': 'L1', 'actual_crop_name': 'CROP_TEFF', 'independent_harvest_date': '2026-11-01',
        'independent_area_harvested': 2, 'independent_qty_harvested': 10, 'independent_post_harvest_loss_pct': 3,
        'independent_qty_stored': 4, 'independent_qty_sold': 5})
    assert picked(row, 'land_id', 'commodity', 'harvest_date') == ('L1', 'teff', '2026-11-01')
    assert picked(row, *INDEPENDENT_VALUES) == (2.0, 10.0, 3.0, 4.0, 5.0)
    assert picked(row, *CLUSTER_VALUES) == (None,) * 5


@pytest.mark.parametrize(('section_id', 'columns'), [
    ('cropsown_sowing_details_section_01', ['cluster_land_id', 'cluster_name', 'cluster_area_sown']),
    ('cropsown_harvest_details_section_01',
     ['cluster_land_id', 'cluster_name', 'cluster_harvest_date', 'cluster_area_harvested', 'cluster_qty_harvested']),
])
def test_the_table_shows_the_clustered_answers(section_id, columns):
    all_widgets = list(widgets(sections()[section_id]))
    [table] = [w for w in all_widgets if w.get('widget-type') == 'dialog-table']
    assert set(columns) <= set(table['widget-data-visible-columns'])
    labels = [w['widget-label'] for w in all_widgets
              if w.get('column-key') in table['widget-data-visible-columns']]
    assert len(labels) == len(set(labels)), labels
