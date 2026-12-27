"""The sown ODK mapper reads the field names the published Sowing form sends, for
clustered and independent rows alike, and keeps the weed control method."""
import importlib
import json
import os
from pathlib import Path

import pytest
from jinja2 import Environment

PACKAGE = os.environ.get('REGISTRY_EXTENSION_MODULE', 'openg2p_registry_cropsown_extension')
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent

pytestmark = pytest.mark.skipif('cropsown' not in PACKAGE, reason='crop transform')


def render(sowing, incidents=None):
    template = (ROOT / 'templates' / 'odk_to_crop_intake.j2').read_text(encoding='utf-8')
    data = {
        'farmer_identity': {'farmer_id': 'FR-0000000001', 'fayda_id': '0000123456789012'},
        'production_season_info': {'crop_year': '2026', 'production_season': 'meher'},
        'sowing_details': sowing,
        'infestation_incidents': incidents or [],
    }
    return json.loads(Environment().from_string(template).render(expanded=data))


def test_clustered_row_reads_the_cluster_field_names_of_the_form():
    row = render([{
        'land_info_id': 'L1', 'cluster_status_ids': 'clustered',
        'clustered_details': {'cluster_name': 'FPC', 'cluster_area_hectare': '2.0',
                              'cluster_area_sown': '1.0', 'cluster_has_pest_disease': 'yes'},
    }])['cs_sowing_details'][0]
    assert row['cluster_area_sown'] == 1.0
    assert row['cluster_has_pest_disease'] is True


def test_clustered_row_without_pest_flag_stays_false():
    row = render([{
        'land_info_id': 'L1', 'cluster_status_ids': 'clustered',
        'clustered_details': {'cluster_area_sown': '1.5'},
    }])['cs_sowing_details'][0]
    assert row['cluster_area_sown'] == 1.5
    assert row['cluster_has_pest_disease'] is False


def test_independent_row_keeps_area_sown_and_has_pest_disease():
    row = render([{
        'land_info_id': 'L2', 'cluster_status_ids': 'independent',
        'independant_details': {'area_sown': '0.75', 'has_pest_disease': 'yes', 'sowing_date_gc': '2026-07-01'},
    }])['cs_sowing_details'][0]
    assert row['area_sown'] == 0.75
    assert row['has_pest_disease'] is True


def test_weed_control_method_is_kept_as_the_register_list_code():
    inc = render([{'land_info_id': 'L1'}], [{
        'infestation_land_info_id': 'L1',
        'weed_occurrence': {'weed_type': 'grassy', 'weed_control_method': 'hand_picking'},
    }])['cs_infestation_details'][0]
    assert inc['weed_control_method'] == 'hand_picking'


def test_disease_type_is_kept_as_the_crop_disease_code():
    # The Sowing form asks Disease Type from CROP_DISEASE (odk/tools/build_mds_forms.py), as the web form does.
    inc = render([{'land_info_id': 'L1'}], [{
        'infestation_land_info_id': 'L1', 'infestation_type_ids': 'disease',
        'disease': {'disease_type': 'rust', 'disease_name': 'Wheat stem rust'},
    }])['cs_infestation_details'][0]
    assert (inc['disease_type'], inc['disease_name']) == ('rust', 'Wheat stem rust')
    # An older form's code (before the pack took the Gen1 code) is read as the new one.
    old = render([{'land_info_id': 'L1'}], [{'infestation_land_info_id': 'L1', 'disease': {'disease_type': 'RUST'}}])
    assert old['cs_infestation_details'][0]['disease_type'] == 'rust'
    assert render([{'land_info_id': 'L1'}], [{'infestation_land_info_id': 'L1'}])['cs_infestation_details'][0]['disease_type'] == ''


def test_several_diseases_are_kept_as_a_list_of_codes():
    # select_multiple answers arrive space separated; each is read as its current code, once, in order.
    row = lambda value: render([{'land_info_id': 'L1'}], [{'infestation_land_info_id': 'L1',
                                                           'disease': {'disease_type': value}}])['cs_infestation_details'][0]
    assert row('rust wilt')['disease_type'] == 'rust,wilt'
    assert row('RUST wilt rust')['disease_type'] == 'rust,wilt'


def test_one_infestation_type_is_stored_as_its_single_code():
    # The Sowing form asks Type of Infestation as one answer (select_one), as the web form's single select.
    inc = render([{'land_info_id': 'L1'}], [{'infestation_land_info_id': 'L1', 'infestation_type_ids': 'weed',
                                             'weed_occurrence': {'weed_type': 'BROADLEAF'}}])['cs_infestation_details'][0]
    assert inc['infestation_type'] == 'INFT_WEED'


def damage(typed):
    incident = {'infestation_land_info_id': 'L1'}
    if typed is not None:
        incident['estimated_damage'] = typed
    return render([{'land_info_id': 'L1'}], [incident])['cs_infestation_details'][0]['estimated_damage_pct']


def registry_refusals(value):
    pytest.importorskip('openg2p_registry_core')
    rules = importlib.import_module(PACKAGE + '.register_domain.services.field_rules')
    return [rules.explain(issue) for issue in rules.clean_records([{'estimated_damage_pct': value}])]


@pytest.mark.parametrize(('typed', 'sent'), [
    (20, 20), (0, 0), (12.5, 12.5), ('20', '20'), ('50%', '50'), (' 50 % ', '50'), (None, None), ('', None), ('  ', None),
])
def test_estimated_damage_is_sent_as_typed_without_the_percent_sign(typed, sent):
    value = damage(typed)
    assert value == sent
    assert registry_refusals(value) == []


@pytest.mark.parametrize('typed', ['0.5 ha', '20 percent', 'half', '%', '50%%', 'ha%', '1,5', 101, '101%', -1])
def test_bad_estimated_damage_reaches_the_registry_which_refuses_it(typed):
    value = damage(typed)
    assert value not in (0, None, '')
    [message] = registry_refusals(value)
    assert message.startswith('Estimated damage pct: enter a number')


def test_incident_crop_and_type_are_sent_under_the_register_fields():
    # the question names and choices of the Sowing form
    row = render([{'land_info_id': 'L1'}], [{
        'infestation_land_info_id': 'L1', 'cluster_status_id': 'independent',
        'crop_name_id': 'CROP_TEFF', 'infestation_type_ids': 'pest',
    }])['cs_infestation_details'][0]
    assert (row['commodity'], row['cluster_status'], row['infestation_type']) == ('teff', 'INDEPENDENT', 'INFT_PEST')
