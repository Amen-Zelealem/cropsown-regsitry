"""Sowing and Harvest Cluster status reads the CLUSTER_STATUS list (CLUSTERED, INDEPENDENT),
as Infestation does: the form, ODK and file import all store CLUSTERED."""
import importlib
import json
import os
from pathlib import Path

import pytest
from jinja2 import Environment
from seed_rows import sections, widgets

PACKAGE = os.environ.get('REGISTRY_EXTENSION_MODULE', 'openg2p_registry_cropsown_extension')
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent
pytestmark = pytest.mark.skipif('cropsown' not in PACKAGE, reason='crop overlay')

BASE = {'farmer_id': 'FR-0000000001', 'fayda_id': '0000 1234 5678 9012', 'crop_year': '2026',
        'production_season': 'SEASON_MEHER'}
ODK_IDENTITY = {'farmer_identity': {'farmer_id': 'FR-0000000001', 'fayda_id': '0000123456789012'},
                'production_season_info': {'crop_year': '2026', 'production_season': 'SEASON_MEHER'},
                '__system': {'submissionDate': '2026-11-11T08:00:00Z'}}
DETAILS = {'sowing': 'cs_sowing_details', 'harvesting': 'cs_harvest_details'}
# The other values a row of each form needs, on both sides.
NEEDED = {'sowing': {'commodity': 'maize', 'area_sown': '1', 'sowing_date': '2026-07-01', 'cluster_season': 'SEASON_MEHER'},
          'harvesting': {'commodity': 'maize', 'harvest_date': '2026-11-01', 'qty_harvested': '8'}}


def file_import(form, row):
    template = (ROOT / 'templates' / f'crop_file_import_{form}_intake.j2').read_text(encoding='utf-8')
    return json.loads(Environment().from_string(template).render(expanded={**BASE, **NEEDED[form], **row}))[DETAILS[form]][0]


def odk(**data):
    template = (ROOT / 'templates' / 'odk_to_crop_intake.j2').read_text(encoding='utf-8')
    return json.loads(Environment().from_string(template).render(expanded={**ODK_IDENTITY, **data}))


def test_sowing_and_harvest_read_the_list_and_its_codes():
    for section_id in ('cropsown_sowing_details_section_01', 'cropsown_harvest_details_section_01'):
        ui = sections()[section_id]
        (column,) = [w for w in widgets(ui) if w.get('column-key') == 'cluster_status']
        source = column['widget-data-source']
        assert source['params']['attribute_id'] == 'CLUSTER_STATUS' and source['valueKey'] == 'value_code'
        assert "'value': 'CLUSTER'" not in str(ui) and "'value': 'CLUSTERED'" in str(ui)


@pytest.mark.parametrize('form', ('sowing', 'harvesting'))
@pytest.mark.parametrize('given,stored', [
    ('CLUSTERED', ['CLUSTERED']),
    ('clustered;independent', ['CLUSTERED', 'INDEPENDENT']),
    ('CLUSTER', ['CLUSTERED']),  # a file made before the list
    ('Cluster; Independent', ['CLUSTERED', 'INDEPENDENT']),
    ('INDEPENDENT', ['INDEPENDENT']),
])
def test_file_import_stores_the_list_codes(form, given, stored):
    record = file_import(form, {'land_id': 'L1', 'cluster_land_id': 'C1', 'cluster_status': given})
    assert record['cluster_status'] == stored
    if 'CLUSTERED' in stored:
        assert record['cluster_land_id'] == 'C1'  # a Clustered row needs its own cluster_land_id


@pytest.mark.parametrize('answer,stored', [
    ('clustered', ['CLUSTERED']),
    ('clustered independent', ['CLUSTERED', 'INDEPENDENT']),
    ('independent', ['INDEPENDENT']),
])
def test_odk_stores_the_list_codes(answer, stored):
    row = {'cluster_status_ids': answer, 'independant_details': {
        'area_sown': 1, 'sowing_date_gc': '2026-07-01', 'independent_harvest_date': '2026-11-01', 'independent_qty_harvested': 8}}
    sowing = odk(sowing_details=[row])['cs_sowing_details'][0]
    harvest = odk(harvesting=[row])['cs_harvest_details'][0]
    assert sowing['cluster_status'] == stored
    assert harvest['cluster_status'] == stored
