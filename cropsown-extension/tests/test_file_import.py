"""The native "Import from file" menu: each intake form has its own file-import data model whose key paths,
pattern and Jinja template take one flat CSV or Excel row; the ODK connector's model stays as it was."""
import importlib
import json
import os
import re
from functools import cache
from pathlib import Path

import pytest
from jinja2 import ChainableUndefined, Environment, Undefined
from jinja2.exceptions import UndefinedError
from seed_rows import rows, widgets

PACKAGE = os.environ.get('REGISTRY_EXTENSION_MODULE', 'openg2p_registry_cropsown_extension')
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent
REPO = ROOT.parents[2]
META = ROOT / 'meta_data'

pytestmark = pytest.mark.skipif('cropsown' not in PACKAGE, reason='crop import')

REGISTER = '6b06a95a-9a6c-5a33-a33d-c1625716c59c'
FORMS = {
    'planning': {'config': '9ad583e8-b792-48f2-aeab-749156903a1f', 'form': '5bf0068c-ce19-46f8-874c-7147997f793b',
                 'details': 'cs_planning_details', 'season': 'cs_intake_season',
                 'required': {'land_id', 'commodity'}},
    'cultivation': {'config': 'c0755be4-bcea-4d8e-9bdf-f91f41bf1e42', 'form': '6be15ab9-0f1b-4c38-995f-395d52a1b17a',
                    'details': 'cs_cultivation_details', 'season': 'cs_common_intake_season',
                    'required': {'land_id', 'commodity'}},
    'sowing': {'config': 'be46f3fd-b78d-4308-bf86-91f8d665a9ab', 'form': '4a7c2c98-0ffb-41d8-8fea-f22349823675',
               'details': 'cs_sowing_details', 'season': 'cs_common_intake_season',
               'required': {'land_id', 'area_sown', 'commodity', 'sowing_date'}},
    'harvesting': {'config': '8fb0d6f0-8c6d-42df-99c3-6147390d6413', 'form': '52150a37-153d-496d-9cd9-2a3815d6e13b',
                   'details': 'cs_harvest_details', 'season': 'cs_common_intake_season',
                   'required': {'land_id', 'commodity', 'harvest_date', 'qty_harvested'}},
}
IDENTITY = {'farmer_id', 'fayda_alias_number', 'crop_year', 'production_season'}
GEO = {'region', 'zone', 'woreda', 'kebele', 'latitude', 'longitude'}
STAFF = ('da_name', 'da_mobile_number', 'supervisor_name', 'supervisor_mobile_number')
STAFF_PREFIXES = {'cs_planning_details': ('',), 'cs_cultivation_details': ('',), 'cs_cluster_details': ('',),
                  'cs_cultivation_cluster_details': ('',), 'cs_sowing_details': ('', 'cluster_'),
                  'cs_harvest_details': ('', 'cluster_')}
CHILD_SECTIONS = {'cs_cluster_details', 'cs_cultivation_cluster_details', 'cs_infestation_details'}
BASE = {'farmer_id': 'FR-0000000001', 'fayda_id': '0000 1234 5678 9012', 'crop_year': '2026',
        'production_season': 'SEASON_MEHER'}
# What a row of each form needs besides its Land ID, so that a test can be about something else.
NEEDED = {'planning': {'commodity': 'CROP_TEFF'}, 'cultivation': {'commodity': 'CROP_TEFF'},
          'sowing': {'commodity': 'CROP_TEFF', 'area_sown': '1', 'sowing_date': '2026-06-01'},
          'harvesting': {'commodity': 'CROP_TEFF', 'harvest_date': '2026-10-01', 'qty_harvested': '1'}}
# And what a Clustered row of Sowing needs besides its Land ID (cluster).
CLUSTER_NEEDED = {'sowing': {'cluster_season': 'SEASON_MEHER'}, 'harvesting': {}}


def sql(folder, name):
    return (META / folder / name).read_text(encoding='utf-8')


# The platform worker renders in ChainableUndefined (a missing key never raises) from 1.2 on, in plain Undefined before.
ENVIRONMENTS = [Undefined, ChainableUndefined]


def render(form, row, undefined=Undefined):
    template = (ROOT / 'templates' / f'crop_file_import_{form}_intake.j2').read_text(encoding='utf-8')
    return json.loads(Environment(undefined=undefined).from_string(template).render(expanded=row))


def header(form):
    return (REPO / 'import-templates' / f'crop_{form}_intake_import_template.csv').read_text(encoding='utf-8').strip().split(',')


@cache
def section_columns():
    """Section mnemonic -> {column key: column definition} of the dialog tables in the register metadata."""
    found = {}
    for row in rows('g2p_register_sections'):
        if row['register_id'] != REGISTER:
            continue
        found[row['section_mnemonic']] = {
            column['column-key']: column for widget in widgets(json.loads(row['section_ui_schema']))
            for column in widget.get('widget-data-columns', []) if column['widget'] != 'oan-geo-point'}
        if 'start_gc' in found[row['section_mnemonic']]:
            # The server works these out from the dates, so the form has no boxes for them.
            for part in ('start_month', 'start_day', 'end_month', 'end_day'):
                found[row['section_mnemonic']].setdefault(part, {'widget': 'number'})
        if row['section_mnemonic'] in STAFF_PREFIXES:
            # The form has no boxes for the staff names any more, but a file may still bring them.
            for prefix in STAFF_PREFIXES[row['section_mnemonic']]:
                for part in STAFF:
                    found[row['section_mnemonic']].setdefault(prefix + part, {'widget': 'text'})
    return found


def sample(column):
    """A value the column accepts, by the kind of widget the register shows for it."""
    widget = column['widget']
    source = column.get('widget-data-source', {})
    if widget == 'number':
        return '2.5'
    if widget == 'date':
        return '2026-06-01'
    if source.get('type') == 'static':
        values = [str(o['value']) for o in source['options']]
        if values == ['True', 'False']:
            return 'yes'
        return ';'.join(values) if widget == 'multi-select' else values[0]
    if source.get('type') == 'api':
        return 'CODE_A;CODE_B' if widget == 'multi-select' else 'CODE_A'
    return 'Sample text'


# The child table a file row can also fill, up to CHILD_GROUPS rows, from numbered column groups
# (<prefix><n>_<field>, n = 1 to CHILD_GROUPS).
CHILD = {'planning': ('cs_cluster_details', 'cluster_'), 'cultivation': ('cs_cultivation_cluster_details', 'cluster_'),
         'sowing': ('cs_infestation_details', 'infestation_')}
CHILD_GROUPS = 3
# Child fields no file column fills: read-only (the registry fills them), removed from the form by an overlay
# (computed by the server), or never shown (the nutrient and
# climate infestation fields, whose infestation types are not in Master Data. Display-only Ethiopian twins
# have no CSV input columns.
CLUSTER_NOT_IMPORTED = {'cluster_id', 'cluster_area_hectare', 'start_month', 'start_day', 'end_month', 'end_day',
                        'start_gc_ec', 'end_gc_ec', 'establishing_date_ec'}
CHILD_NOT_IMPORTED = {
    'cs_cluster_details': CLUSTER_NOT_IMPORTED, 'cs_cultivation_cluster_details': CLUSTER_NOT_IMPORTED,
    'cs_infestation_details': {'infestation_id', 'nutrient_type', 'nutrient_name', 'nutrient_control_method',
                               'nutrient_fertilizer_type', 'nutrient_fertilizer_name', 'nutrient_frequency_of_application',
                               'shock_type', 'shock_event_name', 'climate_control_method', 'recovery_input_type',
                               'observation_date_ec',
                               'recovery_input_name', 'climate_frequency_of_application'}}
CHILD_VALUES = {'land_id': 'C1', 'region': 'ET04', 'zone': 'ET0404', 'woreda': 'ET040404', 'kebele': 'ET040404888003',
                'sub_kebele': 'Goro', 'latitude': '9.1', 'longitude': '38.8', 'cluster_status': 'CLUSTERED',
                'estimated_damage_pct': '20'}


def child_columns(form, group=None):
    """The file's numbered child columns (all groups, or one group)."""
    if form not in CHILD:
        return []
    prefix = CHILD[form][1]
    groups = [group] if group else range(1, CHILD_GROUPS + 1)
    return [name for name in header(form) if any(name.startswith(f'{prefix}{n}_') for n in groups)]


def child_field(form, column):
    """cluster_2_land_id -> land_id; cluster_2_name -> cluster_name; infestation_1_type -> infestation_type."""
    section, prefix = CHILD[form]
    rest = column.split('_', 2)[2]
    return rest if rest in section_columns()[section] else prefix + rest


def full_row(form):
    sections = section_columns()
    details = sections[FORMS[form]['details']]
    children = set(child_columns(form))
    row = dict(BASE)
    for name in header(form):
        if name in IDENTITY:
            continue
        if name in children:
            field = child_field(form, name)
            row[name] = CHILD_VALUES.get(field) or sample(sections[CHILD[form][0]][field])
            continue
        row[name] = {'region': 'ET04', 'zone': 'ET0404', 'woreda': 'ET040404', 'kebele': 'ET040404888003',
                     'latitude': '9.01', 'longitude': '38.74', 'crop_latitude': '9.02', 'crop_longitude': '38.75',
                     'is_planning_record_created': 'no', 'plot_category': 'ANNUAL_CROP', 'ownership_type': 'OWNER',
                     'soil_fertility_type': 'SF_HIGH', 'cluster_status': 'CLUSTER;INDEPENDENT', 'cluster_land_id': 'C1',
                     'is_land_recorded': 'no', 'is_cluster_land_recorded': 'no', 'is_plot_not_registered': 'no',
                     'land_area': '2', 'cluster_region': 'ET04', 'cluster_zone': 'ET0404', 'cluster_woreda': 'ET040404',
                     'cluster_kebele': 'ET040404888003', 'cluster_sub_kebele': 'Goro', 'cluster_latitude': '9.1',
                     'cluster_longitude': '38.8'}.get(name) or sample(details.get(name, {}))
    return row


def inbound(table, model):
    (row,) = [r for r in rows(table) if r['data_model_id'] == model]
    return row


@pytest.mark.parametrize('form', FORMS)
def test_import_configuration_keeps_its_id_and_points_at_the_form_own_data_model(form):
    spec = FORMS[form]
    model = f'file_import_to_crop_{form}_intake'
    (row,) = [r for r in rows('g2p_registry_import_file_configurations')
              if r['import_file_configuration_id'] == spec['config']]
    assert (row['register_id'], row['form_id'], row['data_model_id'], row['import_file_template_mnemonic']) == (
        REGISTER, spec['form'], model, model)
    assert (spec['form'], REGISTER) in {(r['form_id'], r['register_id']) for r in rows('g2p_intake_form_definitions')}


def test_every_form_has_a_separate_model_because_a_model_holds_one_template_per_register():
    ids = [r['data_model_id'] for r in rows('g2p_registry_import_file_configurations')
           if r['data_model_id'].startswith('file_import_to_crop_')]
    assert sorted(ids) == sorted(f'file_import_to_crop_{form}_intake' for form in FORMS)
    for model in ids:
        assert inbound('data_models', model)['data_model_mnemonic'] == model.upper()


@pytest.mark.parametrize('form', FORMS)
def test_key_paths_match_the_import_envelope_and_pattern_reads_the_flat_body(form):
    model = f'file_import_to_crop_{form}_intake'
    assert inbound('incoming_model_key_paths', model)['key_path_id'] == f'{model}_key_path'
    pattern = inbound('incoming_model_semantic_patterns', model)
    assert pattern['semantic_pattern_id'] == f'{model}_pattern'
    assert '$.body' in pattern.values() and 'G2PPassThroughEnricherService' in pattern.values()
    enrichers = importlib.import_module(PACKAGE + '.ingestion_pipeline.enricher_services')
    assert hasattr(enrichers, 'G2PPassThroughEnricherService')


@pytest.mark.parametrize('form', FORMS)
def test_template_row_document_and_file_are_registry_prefixed_and_exist(form):
    model = f'file_import_to_crop_{form}_intake'
    name = f'crop_file_import_{form}_intake.j2'
    assert f'{model}_template' in str(rows('incoming_templates'))
    documents = str(rows('g2p_registry_documents'))
    assert f'{model}_document' in documents and name in documents
    assert (ROOT / 'templates' / name).is_file()


def test_odk_connector_model_and_every_template_name_are_untouched_and_unique():
    keys = inbound('incoming_model_key_paths', 'odk_to_crop_intake')
    assert keys['key_path_id'] == 'odk_to_crop_intake_key_path' and '$.body.message.payload' in keys.values()
    assert 'G2PPassThroughEnricherService' in str(rows('incoming_model_semantic_patterns'))
    assert (ROOT / 'templates' / 'odk_to_crop_intake.j2').is_file()
    stores = [v for r in rows('g2p_registry_documents') for v in r.values()
              if isinstance(v, str) and v.endswith('.j2')]
    names = [n for n in set(stores) if 'file_import' in n]
    assert names and all(n.startswith('crop_') for n in names)


@pytest.mark.parametrize('form', FORMS)
def test_blank_file_is_header_only_and_every_column_is_documented(form):
    path = REPO / 'import-templates' / f'crop_{form}_intake_import_template.csv'
    lines = path.read_text(encoding='utf-8').splitlines()
    assert len(lines) == 1, 'sample rows belong in openg2p-data'
    columns = lines[0].split(',')
    assert len(columns) == len(set(columns)) and IDENTITY <= set(columns)
    doc = (REPO / 'docs/file-import.md').read_text(encoding='utf-8')
    section = doc.split(f'## {form.capitalize()} intake')[1].split('\n## ')[0]
    rows = dict(re.findall(r'^\| `([\w<>]+)` \|[^|]*\| (Yes|No) \|', section, re.MULTILINE))
    # A child column is documented once as <prefix><n>_<field>, for n = 1 to CHILD_GROUPS.
    documented = {c: r for c, r in rows.items() if '<n>' not in c}
    for n in range(1, CHILD_GROUPS + 1):
        documented.update({c.replace('<n>', str(n)): r for c, r in rows.items() if '<n>' in c})
    assert list(documented) == columns
    assert {c for c, required in documented.items() if required == 'Yes'} == (IDENTITY - {'farmer_id', 'fayda_alias_number'}) | FORMS[form]['required']


@pytest.mark.parametrize('form', FORMS)
def test_columns_are_the_register_fields_and_every_column_is_read(form):
    spec = FORMS[form]
    details = section_columns()[spec['details']]
    # The numbered child columns fill the child table: test_child_columns_*.
    columns = set(header(form)) - set(child_columns(form))
    assert columns - IDENTITY - GEO <= set(details), 'a column that is no field of the register section'
    widget_required = {k for k, c in details.items() if c.get('widget-required')} - {'season'}
    assert widget_required <= spec['required']
    result = render(form, full_row(form))
    record = result[spec['details']][0]
    assert set(record) >= columns - IDENTITY - GEO
    # sync_id is not on the form: it marks the row as not entered there.
    assert set(record) <= set(details) | {'sync_id'} and record['sync_id'] == 'INGESTED'
    assert result[spec['season']] == [{'crop_year': '2026', 'production_season': 'SEASON_MEHER'}]


def test_minimal_rows_render_what_the_odk_template_renders_for_the_same_intake():
    odk = (ROOT / 'templates/odk_to_crop_intake.j2').read_text(encoding='utf-8')
    identity = {'farmer_id': 'FR-0000000001', 'fayda_id': '0000123456789012'}
    season = {'crop_year': '2026', 'production_season': 'SEASON_MEHER'}
    cases = {
        'planning': {'address': {'region_display_id': 'ET04', 'kebele_display_id': 'ET040404888003'},
                     'planning': [{'land_info_id': 'L1', 'crop_details': {'crop_name_id': 'teff'}}]},
        'cultivation': {'cult_land_prep': [{'land_info_id': 'L1', 'crop_details': {'crop_name_id': 'teff'}}]},
        'sowing': {'sowing_details': [{'land_info_id': 'L1', 'independant_details': {
            'crop_name_id': 'teff', 'area_sown': 1.5, 'sowing_date_gc': '2026-06-01'}}]},
        'harvesting': {'harvesting': {'land_info_id': 'L1', 'cluster_status_ids': 'independent', 'independant_details': {
            'crop_name_id': 'teff', 'harvest_date': '2026-10-01', 'qty_harvested': 3}}},
    }
    rows = {
        'planning': {'land_id': 'L1', 'commodity': 'teff', 'region': 'ET04', 'kebele': 'ET040404888003'},
        'cultivation': {'land_id': 'L1', 'commodity': 'teff'},
        'sowing': {'land_id': 'L1', 'commodity': 'teff', 'area_sown': '1.5', 'sowing_date': '2026-06-01'},
        'harvesting': {'land_id': 'L1', 'commodity': 'teff', 'harvest_date': '2026-10-01', 'qty_harvested': '3',
                       'cluster_status': 'INDEPENDENT'},
    }
    for form, case in cases.items():
        expected = json.loads(Environment().from_string(odk).render(expanded={
            'farmer_identity': identity, 'production_season_info': season,
            '__system': {'submissionDate': '2026-12-31'}, **case}))
        actual = render(form, {**BASE, **rows[form]})
        assert set(actual) == set(expected) - CHILD_SECTIONS, form
        for key in ('farmer_id', 'fayda_fan_id', 'status', 'lifecycle_stage'):
            assert actual['crop_farmer_lookup'][0][key] == expected['crop_farmer_lookup'][0][key], (form, key)
        assert actual[FORMS[form]['season']] == expected[FORMS[form]['season']]
        for key, value in actual[FORMS[form]['details']][0].items():
            if key in expected[FORMS[form]['details']][0] and key not in {'season', 'region', 'zone', 'woreda', 'kebele'}:
                assert value == expected[FORMS[form]['details']][0][key], (form, key)
        if form == 'planning':
            # the location rides on the farmer lookup; the Address section is not on the form
            assert actual['crop_farmer_lookup'][0]['geo_code_hierarchy_json'] == \
                expected['crop_farmer_lookup'][0]['geo_code_hierarchy_json']


def test_planning_row_maps_columns_to_the_sections_of_the_form():
    result = render('planning', {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', 'land_area': '1.5',
                                 'planned_labor': '4.0', 'is_plot_not_registered': 'No', 'cropping_system': 'CSYS_PURE',
                                 'start_gc': '2026-06-01 00:00:00', 'region': 'et04', 'zone': 'ET0404',
                                 'latitude': '9.0', 'longitude': '38.7'})
    assert result['crop_farmer_lookup'][0]['fayda_fan_id'] == '0000123456789012'
    assert result['cs_planning_details'] == [{
        'land_id': 'L1', 'commodity': 'CROP_TEFF', 'land_area': 1.5, 'planned_labor': 4, 'is_plot_not_registered': False,
        'cropping_system': 'CSYS_PURE', 'start_gc': '2026-06-01', 'region': 'ET04', 'zone': 'ET0404',
        'latitude': '9.0', 'longitude': '38.7', 'season': 'SEASON_MEHER', 'sync_id': 'INGESTED'}]
    assert 'cs_cropsown_location' not in result  # the Address comes from the Farmer Registry
    location = result['crop_farmer_lookup'][0]
    assert location['geo_lowest_level_value_id'] == 'ET0404'
    assert (location['latitude'], location['longitude']) == ('9.0', '38.7')
    assert [h['level_value_id'] for h in location['geo_code_hierarchy_json']['hierarchy']] == ['ET04', 'ET0404']
    assert 'cs_cluster_details' not in result


def test_cultivation_land_prep_methods():
    result = render('cultivation', {**BASE, 'land_id': 'L1', 'land_prep_method': 'LPM_OXEN; lpm_manual'})
    assert result['cs_cultivation_details'][0]['land_prep_method'] == \
        'LPM_OXEN,LPM_MANUAL'


@pytest.mark.parametrize('form', ['planning', 'cultivation', 'sowing', 'harvesting'])
def test_either_the_farmer_id_or_the_fan_is_enough(form):
    only_id = render(form, {**BASE, **NEEDED[form], 'fayda_id': '', 'land_id': 'L1'})['crop_farmer_lookup'][0]
    assert only_id['farmer_id'] == 'FR-0000000001' and only_id['fayda_fan_id'] is None
    only_fan = render(form, {**BASE, **NEEDED[form], 'farmer_id': '', 'land_id': 'L1'})['crop_farmer_lookup'][0]
    assert only_fan['farmer_id'] is None and only_fan['fayda_fan_id'] == '0000123456789012'
    assert 'fayda_fin' not in only_fan


@pytest.mark.parametrize('form', ['planning', 'cultivation', 'sowing', 'harvesting'])
def test_fayda_alias_number_is_the_new_import_header_and_old_header_still_works(form):
    values = {**BASE, **NEEDED[form], 'farmer_id': '', 'fayda_id': '',
              'fayda_alias_number': '0000123456789012', 'land_id': 'L1'}
    assert render(form, values)['crop_farmer_lookup'][0]['fayda_fan_id'] == '0000123456789012'
    values.pop('fayda_alias_number')
    values['fayda_id'] = '0000123456789012'
    assert render(form, values)['crop_farmer_lookup'][0]['fayda_fan_id'] == '0000123456789012'


@pytest.mark.parametrize('form', ['planning', 'cultivation', 'sowing', 'harvesting'])
def test_different_old_and_new_fan_columns_are_refused(form):
    values = {**BASE, **NEEDED[form], 'fayda_alias_number': '0000123456789012',
              'fayda_id': '0000123456789013', 'land_id': 'L1'}
    with pytest.raises(UndefinedError, match='fayda_alias_number and fayda_id contain different values'):
        render(form, values)


def test_planning_submission_id_is_the_farmer_id_or_else_the_fan():
    # The Submissions ID column shows the Farmer ID, or the FAN when there is no Farmer ID; never blank or a name.
    only_id = render('planning', {**BASE, **NEEDED['planning'], 'fayda_id': '', 'land_id': 'L1'})['crop_farmer_lookup'][0]
    assert only_id['record_name'] == 'FR-0000000001'
    only_fan = render('planning', {**BASE, **NEEDED['planning'], 'farmer_id': '', 'land_id': 'L1'})['crop_farmer_lookup'][0]
    assert only_fan['record_name'] == '0000123456789012'


@pytest.mark.parametrize('form', ['planning', 'cultivation', 'sowing', 'harvesting'])
@pytest.mark.parametrize('change,message', [
    ({'fayda_id': '001234567890'}, 'Fayda Alias Number \\(FAN\\) must be 16 digits'),
    ({'fayda_id': '', 'farmer_id': ''}, 'Enter either the Farmer ID or the Fayda Alias Number'),
])
def test_a_12_digit_number_or_no_id_at_all_is_refused_in_plain_words(form, change, message):
    with pytest.raises(UndefinedError, match=message) as caught:
        render(form, {**BASE, 'land_id': 'L1', **change})
    assert 'FIN' not in str(caught.value)


def test_infestation_disease_type_takes_several_codes():
    result = render('sowing', {**BASE, 'land_id': 'L1', 'area_sown': '1', 'commodity': 'maize', 'sowing_date': '2025-06-01',
                               'infestation_1_land_id': 'L1', 'infestation_1_disease_type': 'rust; wilt'})
    assert result['cs_infestation_details'][0]['disease_type'] == ['rust', 'wilt']


def test_sowing_and_harvest_cluster_status_are_lists_and_headers_ignore_case():
    sowing = render('sowing', {**BASE, **NEEDED['sowing'], **CLUSTER_NEEDED['sowing'], 'Land_ID': ' L1 ',
                               'cluster_land_id': 'C1', 'cluster_status': 'cluster; independent'})
    assert sowing['cs_sowing_details'][0] == {
        'land_id': 'L1', 'commodity': 'CROP_TEFF', 'area_sown': 1.0, 'sowing_date': '2026-06-01', 'cluster_land_id': 'C1',
        'cluster_season': 'SEASON_MEHER', 'cluster_status': ['CLUSTERED', 'INDEPENDENT'], 'season': 'SEASON_MEHER',
        'sync_id': 'INGESTED'}
    harvest = render('harvesting', {**BASE, **NEEDED['harvesting'], 'land_id': 'L1', 'qty_harvested': '12'})
    assert harvest['cs_harvest_details'][0] == {
        'land_id': 'L1', 'commodity': 'CROP_TEFF', 'harvest_date': '2026-10-01', 'qty_harvested': 12.0,
        'sync_id': 'INGESTED'}


@pytest.mark.parametrize('form,change,message', [
    ('planning', {'fayda_id': '12345'}, 'Fayda Alias Number .FAN. must be 16 digits'),
    ('planning', {'crop_year': '26'}, 'Crop year must be a four-digit year'),
    ('planning', {'production_season': ''}, 'Production season is required'),
    ('planning', {'land_area': 'many'}, 'column land_area must be a number'),
    ('planning', {'planned_labor': 'x'}, 'column planned_labor must be a whole number'),
    ('planning', {'start_gc': '01/06/2026'}, 'column start_gc must be a date'),
    ('planning', {'is_plot_not_registered': 'maybe'}, 'column is_plot_not_registered must be yes or no'),
    ('sowing', {'cluster_status': 'FIELD'}, 'column cluster_status takes CLUSTERED and INDEPENDENT'),
])
def test_a_value_the_register_cannot_take_fails_the_row_naming_the_column(form, change, message):
    with pytest.raises(UndefinedError, match=message):
        render(form, {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', **change})


def test_cultivation_yes_keeps_only_the_land_id_and_area():
    row = {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', 'land_area': '2', 'is_planning_record_created': 'yes',
           'plot_category': 'ANNUAL_CROP', 'region': 'et04', 'latitude': '9.01', 'crop_latitude': '9.02',
           'crop_longitude': '38.75'}
    record = render('cultivation', row)['cs_cultivation_details'][0]
    assert record['is_planning_record_created'] is True and (record['land_id'], record['land_area']) == ('L1', 2.0)
    assert not {'plot_category', 'region', 'latitude'} & set(record)
    assert (record['crop_latitude'], record['crop_longitude']) == ('9.02', '38.75')


def test_cultivation_no_keeps_the_land_columns():
    row = {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', 'is_planning_record_created': 'no',
           'plot_category': 'ANNUAL_CROP', 'region': 'et04', 'kebele': 'ET040404888003', 'latitude': '9.01',
           'longitude': '38.74'}
    record = render('cultivation', row)['cs_cultivation_details'][0]
    assert record['is_planning_record_created'] is False
    assert (record['plot_category'], record['region'], record['kebele'], record['latitude'], record['longitude']) == (
        'ANNUAL_CROP', 'ET04', 'ET040404888003', '9.01', '38.74')


@pytest.mark.parametrize('form', ('sowing', 'harvesting'))
def test_a_clustered_row_needs_its_cluster_land_id(form):
    # Required as on the web form and in ODK: a blank one is refused, not filled from land_id.
    base = {**BASE, **NEEDED[form], **CLUSTER_NEEDED[form]}
    for status in ('CLUSTER', 'CLUSTER;INDEPENDENT'):
        with pytest.raises(UndefinedError, match=r'^Land ID \(cluster\) is required$'):
            render(form, {**base, 'land_id': 'L1', 'cluster_status': status})
    record = render(form, {**base, 'cluster_land_id': 'C9', 'cluster_status': 'CLUSTER'})[FORMS[form]['details']][0]
    assert record['cluster_land_id'] == 'C9'
    record = render(form, {**base, 'land_id': 'L1', 'cluster_land_id': 'C9', 'cluster_status': 'CLUSTER;INDEPENDENT'})
    assert (record[FORMS[form]['details']][0]['land_id'], record[FORMS[form]['details']][0]['cluster_land_id']) == ('L1', 'C9')


@pytest.mark.parametrize('form', ('sowing', 'harvesting'))
def test_yes_keeps_only_the_land_id_and_no_keeps_the_land(form):
    row = {**BASE, **NEEDED[form], **CLUSTER_NEEDED[form], 'land_id': 'L1', 'cluster_land_id': 'C1', 'cluster_status': 'CLUSTER;INDEPENDENT',
           'plot_category': 'ANNUAL_CROP', 'region': 'et04', 'latitude': '9.01', 'cluster_region': 'ET04',
           'cluster_sub_kebele': 'Goro'}
    record = render(form, {**row, 'is_land_recorded': 'yes', 'is_cluster_land_recorded': 'yes'})[FORMS[form]['details']][0]
    assert record['is_land_recorded'] is True and record['is_cluster_land_recorded'] is True
    assert not {'plot_category', 'region', 'latitude', 'cluster_region', 'cluster_sub_kebele'} & set(record)
    record = render(form, {**row, 'is_land_recorded': 'no', 'is_cluster_land_recorded': 'no'})[FORMS[form]['details']][0]
    assert (record['plot_category'], record['region'], record['latitude'], record['cluster_region'],
            record['cluster_sub_kebele']) == ('ANNUAL_CROP', 'ET04', '9.01', 'ET04', 'Goro')


def test_planning_rows_take_the_crop_location_as_text():
    # Crop latitude and Crop longitude on each Planning row.
    record = render('planning', {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', 'season': 'SEASON_MEHER',
                                 'crop_latitude': '9.02', 'crop_longitude': '38.75'})['cs_planning_details'][0]
    assert (record['crop_latitude'], record['crop_longitude']) == ('9.02', '38.75')
    record = render('planning', {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF'})['cs_planning_details'][0]
    assert 'crop_latitude' not in record and 'crop_longitude' not in record  # blank: not given
    with pytest.raises(UndefinedError, match='column crop_latitude must be a number'):
        render('planning', {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', 'crop_latitude': 'north'})


@pytest.mark.parametrize('form', FORMS)
def test_the_template_knows_exactly_the_columns_of_its_blank_file(form):
    template = (ROOT / 'templates' / f'crop_file_import_{form}_intake.j2').read_text(encoding='utf-8')
    listed = re.search(r"\{% set file_columns = (\[.*?\]) %\}", template).group(1)
    assert json.loads(listed.replace("'", '"')) == header(form)[:2] + ['fayda_id'] + header(form)[2:]


@pytest.mark.parametrize('undefined', ENVIRONMENTS)
@pytest.mark.parametrize('form,other', [(f, o) for f in FORMS for o in FORMS if f != o])
def test_a_file_made_for_another_form_fails_the_row_naming_its_unexpected_columns(form, other, undefined):
    # e.g. a Planning file uploaded under the Cultivation import must not become a Cultivation intake, in either Jinja environment.
    label = {'harvesting': 'Harvest'}.get(form, form.capitalize())
    unexpected = [c for c in header(other) if c not in header(form)]
    with pytest.raises(UndefinedError) as error:
        render(form, full_row(other), undefined)
    message = str(error.value)
    assert message.startswith(f'This file is not made for the {label} import. Unexpected columns: {", ".join(unexpected[:5])}')
    assert f'Use the {label} sample file (Download sample file in Import from file)' in message
    assert (f' and {len(unexpected) - 5} more.' in message) == (len(unexpected) > 5)


@pytest.mark.parametrize('form', FORMS)
@pytest.mark.parametrize('undefined', ENVIRONMENTS)
@pytest.mark.parametrize('columns', [
    {'\ufffdPNG\x1a': '', 'IHDR\x00\x00': '\x00'},   # the bytes of an image read as a sheet
    {'name': 'Abebe', 'village': 'Gara'},                 # a sheet with other columns
])
def test_a_file_with_no_column_of_the_form_says_it_is_not_a_csv_or_excel_file_of_the_template(form, undefined, columns):
    label = {'harvesting': 'Harvest'}.get(form, form.capitalize())
    with pytest.raises(UndefinedError, match=rf'This file is not a CSV or Excel file of the {label} template.*Download sample file'):
        render(form, columns, undefined)


def test_the_upload_message_says_the_file_was_uploaded_not_imported():
    # The platform shows import_successful when the file is queued; rows are checked afterwards.
    messages = {r['language_code']: json.loads(r['core_translation'])['import_successful']
                for r in rows('registry_languages')}
    english = messages.pop('en')
    assert english == 'File uploaded. Check Incoming Messages for the result of each row.'
    assert len(messages) == 3 and all(re.search('[a-z]|[\u1200-\u139f]', m) and m != english for m in messages.values())


def test_the_import_menu_shows_a_label_for_each_crop_import():
    # The menu translates an import configuration by its import_file_template_mnemonic.
    labels = {}
    for row in rows('registry_languages'):
        if row['language_code'] == 'en':
            labels = {**json.loads(row['core_translation']), **json.loads(row['domain_translation'])}
    assert {form: labels.get(f'file_import_to_crop_{form}_intake') for form in FORMS} == {
        'planning': 'Planning (with clusters)', 'cultivation': 'Cultivation (with cultivation clusters)',
        'sowing': 'Sowing (with infestations)', 'harvesting': 'Harvest'}


# --- Child rows in the same row: up to three clusters, cultivation clusters or infestations -------------

@pytest.mark.parametrize('form', CHILD)
def test_child_columns_are_three_groups_of_the_child_fields_and_every_one_is_read(form):
    section = CHILD[form][0]
    child = section_columns()[section]
    groups = [child_columns(form, n) for n in range(1, CHILD_GROUPS + 1)]
    fields = [[child_field(form, c) for c in group] for group in groups]
    assert fields[0] == fields[1] == fields[2] and len(set(fields[0])) == len(fields[0])
    assert set(fields[0]) <= set(child)
    assert set(child) - set(fields[0]) == CHILD_NOT_IMPORTED[section]
    assert header(form)[-len(child_columns(form)):] == child_columns(form), 'the child groups come last, in order'
    result = render(form, full_row(form))
    assert len(result[FORMS[form]['details']]) == 1 and len(result[section]) == CHILD_GROUPS
    assert all(set(row) == set(fields[0]) for row in result[section])


@pytest.mark.parametrize('form', CHILD)
def test_a_row_without_child_values_has_no_child_rows(form):
    row = {**BASE, **NEEDED[form], 'land_id': 'L1', **{c: '' for c in child_columns(form)}}
    assert CHILD[form][0] not in render(form, row)


def test_a_planning_row_carries_its_clusters_in_the_same_intake_and_skips_blank_groups():
    row = {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', 'cluster_1_land_id': 'C1', 'cluster_1_name': 'Gara',
           'cluster_1_fpc_type': 'green', 'cluster_1_region': 'et04', 'cluster_1_latitude': '9.1',
           'cluster_1_area_timad': '8', 'cluster_1_number_of_smallholders': '12.0',
           'cluster_1_start_gc': '2026-06-01 00:00:00', 'cluster_3_land_id': 'C3', 'cluster_3_plan': '1.5'}
    result = render('planning', row)
    assert result['cs_planning_details'][0]['land_id'] == 'L1'
    assert result['cs_cluster_details'] == [
        {'land_id': 'C1', 'cluster_name': 'Gara', 'fpc_type': 'GREEN', 'region': 'ET04', 'latitude': '9.1',
         'cluster_area_timad': 8.0, 'number_of_smallholders': 12, 'start_gc': '2026-06-01', 'season': 'SEASON_MEHER'},
        {'land_id': 'C3', 'cluster_plan': 1.5, 'season': 'SEASON_MEHER'}]  # blank season: the production season


def test_a_cultivation_row_carries_its_cultivation_clusters():
    row = {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', 'cluster_2_land_id': 'K2', 'cluster_2_season': 'SEASON_MEHER',
           'cluster_2_collected_land': '2'}
    assert render('cultivation', row)['cs_cultivation_cluster_details'] == [
        {'land_id': 'K2', 'season': 'SEASON_MEHER', 'collected_land': 2.0}]


def test_a_sowing_row_carries_its_infestations():
    row = {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', 'area_sown': '1', 'sowing_date': '2026-06-01',
           'infestation_1_land_id': 'L1', 'infestation_1_cluster_status': 'cluster', 'infestation_1_cluster_name': 'Gara',
           'infestation_1_type': 'INFT_PEST', 'infestation_1_pest_type': 'PEST_STALK_BORER',
           'infestation_1_pesticide_type': 'Insecticide', 'infestation_1_observation_date': '2026-07-01',
           'infestation_1_estimated_damage_pct': '20',
           'infestation_2_land_id': 'L1', 'infestation_2_type': 'INFT_WEED', 'infestation_2_weed_control_method': 'HAND_PICKING'}
    assert render('sowing', row)['cs_infestation_details'] == [
        {'land_id': 'L1', 'cluster_status': 'CLUSTERED', 'cluster_name': 'Gara', 'infestation_type': 'INFT_PEST',
         'pest_type': 'PEST_STALK_BORER', 'pesticide_type': 'insecticide', 'observation_date': '2026-07-01',
         'estimated_damage_pct': '20'},
        {'land_id': 'L1', 'infestation_type': 'INFT_WEED', 'weed_control_method': 'hand_picking'}]


@pytest.mark.parametrize('form,change,message', [
    ('planning', {'cluster_2_name': 'Gara'}, 'Land ID is required for cluster 2'),
    ('planning', {'cluster_1_land_id': 'C1', 'cluster_1_area_timad': 'eight'}, 'column cluster_1_area_timad must be a number'),
    ('planning', {'cluster_1_land_id': 'C1', 'cluster_1_number_of_smallholders': 'x'},
     'column cluster_1_number_of_smallholders must be a whole number'),
    ('planning', {'cluster_3_land_id': 'C1', 'cluster_3_end_gc': '31/12/2026'}, 'column cluster_3_end_gc must be a date'),
    ('planning', {'cluster_1_land_id': 'C1', 'cluster_1_fpc_type': 'BLUE'}, 'column cluster_1_fpc_type must be one of GREEN'),
    ('planning', {'cluster_4_land_id': 'C4'}, 'Unexpected columns: cluster_4_land_id'),
    ('planning', {'cluster_land_id': 'C1'}, 'Unexpected columns: cluster_land_id'),
    ('cultivation', {'cluster_1_plan': '2'}, 'Land ID is required for cultivation cluster 1'),
    ('sowing', {'infestation_1_type': 'INFT_PEST'}, 'Land ID is required for infestation 1'),
    ('sowing', {'infestation_2_land_id': 'L1', 'infestation_2_pesticide_type': 'poison'},
     'column infestation_2_pesticide_type must be one of insecticide'),
    ('sowing', {'infestation_1_land_id': 'L1', 'infestation_1_observation_date': '01/07/2026'},
     'column infestation_1_observation_date must be a date'),
])
def test_a_child_value_the_register_cannot_take_fails_the_row_naming_the_column(form, change, message):
    with pytest.raises(UndefinedError, match=message):
        render(form, {**BASE, **NEEDED[form], 'land_id': 'L1', **change})


@pytest.mark.parametrize('form', sorted(FORMS))
@pytest.mark.parametrize('farmer_id', ['FR-0123456789', 'FR-2345678901', 'fr-0123456789'])
def test_file_import_takes_a_ten_digit_farmer_id(form, farmer_id):
    extra = {'sowing': {'area_sown': '1', 'sowing_date': '2026-06-01'},
             'harvesting': {'harvest_date': '2026-06-01', 'qty_harvested': '1'}}.get(form, {})
    row = render(form, {**BASE, 'farmer_id': farmer_id, 'land_id': 'L1', 'commodity': 'CROP_TEFF', **extra})
    assert row['crop_farmer_lookup'][0]['farmer_id'] == farmer_id.upper()


@pytest.mark.parametrize('form', sorted(FORMS))
@pytest.mark.parametrize('undefined', ENVIRONMENTS)
@pytest.mark.parametrize('farmer_id', ['FR-123456789012', 'FR-123456789'])
def test_file_import_refuses_a_farmer_id_with_the_readable_message(form, farmer_id, undefined):
    with pytest.raises(UndefinedError) as refused:
        render(form, {**BASE, 'farmer_id': farmer_id, 'land_id': 'L1', 'commodity': 'CROP_TEFF'}, undefined)
    assert str(refused.value) == 'Farmer ID must be FR- plus 10 digits'


@pytest.mark.parametrize('form', sorted(FORMS))
@pytest.mark.parametrize('undefined', ENVIRONMENTS)
def test_file_import_without_a_farmer_id_or_fan_column_is_refused(form, undefined):
    row = {key: value for key, value in BASE.items() if key not in ('farmer_id', 'fayda_id')}
    with pytest.raises(UndefinedError, match='^Enter either the Farmer ID or the Fayda Alias Number .FAN.$'):
        render(form, {**row, 'land_id': 'L1', 'commodity': 'CROP_TEFF'}, undefined)


@pytest.mark.parametrize('form', sorted(FORMS))
@pytest.mark.parametrize('farmer_id', ['FR-', 'FR-123456789', 'FR-12345678901', 'FR-1234567890123', 'FR-12345A7890', '1234567890',
                                       'FR-' + '١' * 10, 'FR-' + '١' * 12, 'FR-' + '１' * 10])
def test_file_import_rejects_other_farmer_id_lengths(form, farmer_id):
    with pytest.raises(UndefinedError, match='^Farmer ID must be FR- plus 10 digits$'):
        render(form, {**BASE, 'farmer_id': farmer_id, 'land_id': 'L1', 'commodity': 'CROP_TEFF'})


# Latitude and longitude: a negative decimal is a place too; 91 or -181 degrees is not.
COORDINATE_COLUMNS = {
    'planning': ['latitude', 'longitude', 'crop_latitude', 'crop_longitude', 'cluster_1_latitude', 'cluster_1_longitude'],
    'cultivation': ['latitude', 'longitude', 'crop_latitude', 'crop_longitude', 'cluster_1_latitude', 'cluster_1_longitude'],
    'sowing': ['latitude', 'longitude', 'cluster_latitude', 'cluster_longitude'],
    'harvesting': ['latitude', 'longitude', 'cluster_latitude', 'cluster_longitude'],
}
COORDINATE_ROWS = [(form, column) for form, columns in COORDINATE_COLUMNS.items() for column in columns]


def coordinate_row(form, column, value):
    row = {**BASE, **NEEDED[form], 'land_id': 'L1', column: value}
    if column in ('latitude', 'longitude'):  # the land's position is kept as a pair
        row['longitude' if column == 'latitude' else 'latitude'] = '1'
    if column.startswith('cluster_1_'):
        row['cluster_1_land_id'] = 'L1'
    return row


@pytest.mark.parametrize('form,column', COORDINATE_ROWS)
def test_import_accepts_negative_coordinates_and_keeps_them_exactly(form, column):
    limit = 90 if column.endswith('latitude') else 180
    for value in (f'-{limit}', '-12.3456789', '-123.4567891' if limit == 180 else '-12.3000', str(limit), '0', '9.0300'):
        result = render(form, coordinate_row(form, column, value))
        assert value in json.dumps(result), (form, column, value)


@pytest.mark.parametrize('form,column', COORDINATE_ROWS)
def test_import_refuses_coordinates_outside_their_range_in_plain_words(form, column):
    limit = 90 if column.endswith('latitude') else 180
    with pytest.raises(UndefinedError, match=f'column {column} must be between -{limit} and {limit} degrees, got {limit}.5'):
        render(form, coordinate_row(form, column, f'{limit}.5'))
    with pytest.raises(UndefinedError, match=f'column {column} must be between -{limit} and {limit} degrees, got -{limit + 1}'):
        render(form, coordinate_row(form, column, f'-{limit + 1}'))


@pytest.mark.parametrize('value', ['north', '--5', '5-', '-', '1.2.3', '9,5'])
def test_import_refuses_a_coordinate_that_is_not_a_number(value):
    with pytest.raises(UndefinedError, match='column latitude must be a number'):
        render('planning', coordinate_row('planning', 'latitude', value))


def test_other_numbers_still_refuse_a_minus_sign():
    with pytest.raises(UndefinedError, match='column land_area must be a number'):
        render('planning', {**BASE, 'land_id': 'L1', 'commodity': 'CROP_TEFF', 'land_area': '-1'})


PAIRS = {
    'planning': [('latitude', 'longitude'), ('crop_latitude', 'crop_longitude')],
    'cultivation': [('latitude', 'longitude'), ('crop_latitude', 'crop_longitude')],
    'sowing': [('latitude', 'longitude'), ('cluster_latitude', 'cluster_longitude')],
    'harvesting': [('latitude', 'longitude'), ('cluster_latitude', 'cluster_longitude')],
}


@pytest.mark.parametrize('form,pair', [(form, pair) for form, pairs in PAIRS.items() for pair in pairs])
def test_the_departments_coordinate_pair_is_kept_unchanged(form, pair):
    # latitude -12.3456789, longitude -123.4567891: unchanged, as written, outside Ethiopia included
    row = {**BASE, **NEEDED[form], 'land_id': 'L1', pair[0]: '-12.3456789', pair[1]: '-123.4567891'}
    text = json.dumps(render(form, row))
    assert '"-12.3456789"' in text and '"-123.4567891"' in text


@pytest.mark.parametrize('form', ['planning', 'cultivation', 'sowing', 'harvesting'])
def test_a_refused_row_shows_the_sentence_as_written(form):
    with pytest.raises(UndefinedError) as refused:
        render(form, {**BASE, 'land_id': 'L1', 'latitude': '95'})
    assert str(refused.value) == 'column latitude must be between -90 and 90 degrees, got 95'


def test_a_planning_location_without_administrative_units_reaches_the_record():
    result = render('planning', {**BASE, **NEEDED['planning'], 'land_id': 'L1', 'latitude': '9.0', 'longitude': '38.7'})
    lookup = result['crop_farmer_lookup'][0]
    assert (lookup['latitude'], lookup['longitude']) == ('9.0', '38.7')


@pytest.mark.parametrize('undefined', ENVIRONMENTS)
def test_harvest_ethiopian_date_is_not_a_file_column(undefined):
    assert 'harvest_date_ec' not in header('harvesting')
    with pytest.raises(UndefinedError, match='Unexpected columns: harvest_date_ec'):
        render('harvesting', {
            **BASE,
            **NEEDED['harvesting'],
            'land_id': 'L1',
            'harvest_date_ec': '2016-01-01',
        }, undefined)
