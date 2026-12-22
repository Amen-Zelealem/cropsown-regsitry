"""ODK submissions carry Master Data geo unit ids, never the retired
REGION/ZONE/WOREDA/KEBELE code-list values, and the record gets the hierarchy
document the staff portal's geo-hierarchy widget reads. Since openg2p-data #97 a
kebele id is Gen1's own code (30303001001): the older shapes of that code (zero-padded,
or ET + 12 digits as this transform wrote them for the previous geography) are turned
back into it."""
import importlib
import json
import os
from pathlib import Path

import pytest
from jinja2 import Environment

PACKAGE = os.environ.get('REGISTRY_EXTENSION_MODULE', 'openg2p_registry_cropsown_extension')
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent

pytestmark = pytest.mark.skipif('cropsown' not in PACKAGE, reason='crop transform')


def render(data):
    template = (ROOT / 'templates' / 'odk_to_crop_intake.j2').read_text(encoding='utf-8')
    return json.loads(Environment().from_string(template).render(expanded=data))


def submission(address, planning):
    return {
        'farmer_identity': {'farmer_id': 'FR-0000000001', 'fayda_id': '0000123456789012'},
        'production_season_info': {'crop_year': '2026', 'production_season': 'meher'},
        'address': address,
        'planning': planning,
    }


@pytest.mark.parametrize('address', [
    # the current form: region slug, bare zone / woreda codes, 12-digit CSA kebele code
    {'region_display_id': 'amhara', 'zone_display_id': 'ET0303', 'woreda_display_id': 'ET030303',
     'kebele_id': '030303001001'},
    # an older form still sending the code-list values
    {'region_display_id': 'REGION_ET03', 'zone_display_id': 'ZONE_ET0303',
     'woreda_display_id': 'WOREDA_ET030303', 'kebele_id': 'KEBELE_ET030303001001'},
    # ids as the previous geography had them (ET + 12 digits)
    {'region_display_id': 'ET03', 'zone_display_id': 'ET0303', 'woreda_display_id': 'ET030303',
     'kebele_id': 'ET030303001001'},
])
def test_record_address_is_master_data_pcodes(address):
    result = render(submission(address, [{}]))
    assert 'cs_cropsown_location' not in result  # the Address comes from the Farmer Registry
    for section in ('crop_farmer_lookup',):
        row = result[section][0]
        assert (row['region'], row['zone'], row['woreda'], row['kebele']) == (
            'ET03', 'ET0303', 'ET030303', '30303001001')
        assert row['geo_lowest_level_value_id'] == '30303001001'
        hierarchy = row['geo_code_hierarchy_json']
        assert hierarchy['lowest_level_value_id'] == '30303001001'
        assert [(h['level_id'], h['level_mnemonic'], h['level_value_id']) for h in hierarchy['hierarchy']] == [
            ('l1', 'region', 'ET03'), ('l2', 'zone', 'ET0303'),
            ('l3', 'woreda', 'ET030303'), ('l4', 'kebele', '30303001001')]
    plot = result['cs_planning_details'][0]
    assert not any(str(plot[k]).startswith(('REGION_', 'ZONE_', 'WOREDA_', 'KEBELE_'))
                   for k in ('region', 'zone', 'woreda', 'kebele'))


@pytest.mark.parametrize('kebele', ['10101888001', '140101101001', '01010496_pula_new'])
def test_a_gen1_kebele_id_is_kept_as_given(kebele):
    address = {'region_display_id': 'ET01', 'zone_display_id': 'ET0101', 'woreda_display_id': 'ET010101',
               'kebele_id': kebele}
    row = render(submission(address, [{}]))['crop_farmer_lookup'][0]
    assert row['kebele'] == row['geo_lowest_level_value_id'] == kebele


def test_record_without_address_has_no_hierarchy():
    row = render(submission({}, [{}]))['crop_farmer_lookup'][0]
    assert row['region'] == '' and row['kebele'] == ''
    assert row['geo_lowest_level_value_id'] is None
    assert row['geo_code_hierarchy_json'] is None


def test_plot_and_cluster_rows_carry_pcodes():
    planning = [{
        'region_name_id': 'REGION_ET04', 'zone_name_id': 'ZONE_ET0404',
        'woreda_name_id': 'ET040404', 'kebele_id': 'KEBELE_ET040404888003',
        'cluster_information': [{
            'cluster_region_id': 'oromia', 'cluster_zone_id': 'ET0404',
            'cluster_woreda_id': 'WOREDA_ET040404', 'cluster_kebele_id': '40404888003',
        }],
    }]
    result = render(submission({}, planning))
    for section in ('cs_planning_details', 'cs_cluster_details'):
        row = result[section][0]
        assert (row['region'], row['zone'], row['woreda'], row['kebele']) == (
            'ET04', 'ET0404', 'ET040404', '40404888003'), section
