"""Schema moves preserve every owning form, rather than waiving missing fields."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

import pytest
SPEC = importlib.util.spec_from_file_location('metadata_comparison',Path(__file__).resolve().parents[1]/'ci/refactor/compare_new_dev.py')
comparison = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(comparison)


def fixture():
    path = 'register.crop_year'
    rows = [{'section_id':'identity','section_register_id':'register','removed_field_paths':[path]}]
    metadata = {'g2p_register_sections':[{'section_id':'season','section_register_id':'register',
        'section_ui_schema':{'section-required-for-submit':True,'widgets':[{'widget':'number','widget-data-path':path}]}}],
        'g2p_intake_form_ui_tab_sections':[{'tab_id':tab,'section_id':section} for tab in ('planning','cultivation','sowing','production') for section in ('identity','season')],
        'g2p_register_ui_tab_sections':[]}
    rule = {'from_section':'identity','to_section':'season','path':path,'mechanism':'section_move'}
    return rows,metadata,[rule]


@pytest.mark.parametrize('failure',[None,'one-tab-missing','field-missing','register-changed','not-required','unreviewed','duplicate-rule'])
def test_move_requires_same_field_register_and_every_intake_tab(failure):
    rows,metadata,rules = fixture()
    if failure=='one-tab-missing': metadata['g2p_intake_form_ui_tab_sections'].remove({'tab_id':'production','section_id':'season'})
    if failure=='field-missing': metadata['g2p_register_sections'][0]['section_ui_schema']['widgets']=[]
    if failure=='register-changed': metadata['g2p_register_sections'][0]['section_register_id']='another-register'
    if failure=='not-required': metadata['g2p_register_sections'][0]['section_ui_schema']['section-required-for-submit']=False
    if failure=='unreviewed': rules=[]
    if failure=='duplicate-rule': rules.append(deepcopy(rules[0]))
    comparison.reconcile_sections(rows,metadata,rules)
    assert bool(rows[0]['unexplained_removed_field_paths']) == bool(failure)


@pytest.mark.parametrize('failure',[None,'editable','not-display','no-register-binding','original-still-register-section'])
def test_source_projection_must_remain_registered_read_only_display(failure):
    rows,metadata,rules = fixture()
    rules[0]['mechanism']='approved_farmer_projection'
    widget=metadata['g2p_register_sections'][0]['section_ui_schema']['widgets'][0]
    widget.update(widget='display',**{'widget-readonly':True})
    metadata['g2p_register_ui_tab_sections']=[{'tab_id':'register-tab','section_id':'season'}]
    if failure=='editable': widget['widget-readonly']=False
    if failure=='not-display': widget['widget']='text'
    if failure=='no-register-binding': metadata['g2p_register_ui_tab_sections']=[]
    if failure=='original-still-register-section': metadata['g2p_register_ui_tab_sections'].append({'tab_id':'register-tab','section_id':'identity'})
    comparison.reconcile_sections(rows,metadata,rules)
    assert bool(rows[0]['unexplained_removed_field_paths']) == bool(failure)


@pytest.mark.parametrize('failure',[None,'no-owning-tabs','owning-tab-missing-target'])
def test_retired_source_section_names_the_tabs_that_owned_it(failure):
    rows,metadata,rules = fixture()
    metadata['g2p_intake_form_ui_tab_sections'] = [binding for binding in metadata['g2p_intake_form_ui_tab_sections']
                                                   if binding['section_id'] != 'identity']
    rules[0]['owning_tabs'] = ['planning','cultivation','sowing','production']
    if failure=='no-owning-tabs': del rules[0]['owning_tabs']
    if failure=='owning-tab-missing-target': rules[0]['owning_tabs'].append('another-tab')
    comparison.reconcile_sections(rows,metadata,rules)
    assert bool(rows[0]['unexplained_removed_field_paths']) == bool(failure)


@pytest.mark.parametrize('failure',[None,'still-present','replacement-missing','register-changed','unreviewed'])
def test_retired_field_needs_its_replacement_in_the_same_section(failure):
    rows = [{'section_id':'planning','section_register_id':'register','removed_field_paths':['crop_variety']}]
    schema = {'widgets':[{'widget':'select','widget-data-path':'seed_variety'}]}
    metadata = {'g2p_register_sections':[{'section_id':'planning','section_register_id':'register','section_ui_schema':schema}],
                'g2p_intake_form_ui_tab_sections':[],'g2p_register_ui_tab_sections':[]}
    rules = [{'from_section':'planning','path':'crop_variety','mechanism':'retired_field','replaced_by':'seed_variety'}]
    if failure=='still-present': schema['widgets'].append({'widget':'select','widget-data-path':'crop_variety'})
    if failure=='replacement-missing': schema['widgets']=[]
    if failure=='register-changed': metadata['g2p_register_sections'][0]['section_register_id']='another-register'
    if failure=='unreviewed': rules=[]
    comparison.reconcile_sections(rows,metadata,rules)
    assert bool(rows[0]['unexplained_removed_field_paths']) == bool(failure)


@pytest.mark.parametrize('failure',[None,'still-present','column-dropped','register-changed','unreviewed'])
def test_a_field_that_left_the_form_stays_stored(failure):
    rows = [{'section_id':'planning','section_register_id':'register','removed_field_paths':['da_name']}]
    schema = {'widgets':[{'widget':'text','widget-data-path':'land_id'}]}
    metadata = {'g2p_register_sections':[{'section_id':'planning','section_register_id':'register','section_ui_schema':schema}],
                'g2p_intake_form_ui_tab_sections':[],'g2p_register_ui_tab_sections':[]}
    rules = [{'from_section':'planning','path':'da_name','mechanism':'left_form'}]
    stored = {'register':{'da_name','land_id'}}
    if failure=='still-present': schema['widgets'].append({'widget':'text','widget-data-path':'da_name'})
    if failure=='column-dropped': stored['register'].remove('da_name')
    if failure=='register-changed': metadata['g2p_register_sections'][0]['section_register_id']='another-register'
    if failure=='unreviewed': rules=[]
    comparison.reconcile_sections(rows,metadata,rules,stored)
    assert bool(rows[0]['unexplained_removed_field_paths']) == bool(failure)


def test_every_field_missing_from_a_row_form_is_named():
    """The comparison CI makes after its database rehearsal, for the row sections, from the files alone."""
    from test_metadata_consistency import columns, seed_rows
    root = Path(__file__).resolve().parents[1]
    live = json.loads((root / 'reference/new-dev/metadata.json').read_text(encoding='utf-8'))
    rules = json.loads((root / 'reference/metadata-transitions.json').read_text(encoding='utf-8'))['transitions']
    current = [{**row,'section_ui_schema':json.loads(row['section_ui_schema'])} for row in seed_rows.rows('g2p_register_sections')]
    schemas = {row['section_id']:row['section_ui_schema'] for row in current}
    rows = [{'section_id':row['section_id'],'section_register_id':row['section_register_id'],
             'removed_field_paths':sorted(comparison.paths(row['section_ui_schema'])-comparison.paths(schemas[row['section_id']]))}
            for entry in live['registers'] for row in entry['sections'] if row['section_id'] in schemas]
    metadata = {'g2p_register_sections':current,'g2p_intake_form_ui_tab_sections':seed_rows.rows('g2p_intake_form_ui_tab_sections'),
                'g2p_register_ui_tab_sections':seed_rows.rows('g2p_register_ui_tab_sections')}
    stored = {row['register_id']:columns(row['register_mnemonic']) for row in seed_rows.rows('g2p_register_definitions')}
    comparison.reconcile_sections(rows,metadata,rules,stored)
    assert {row['section_id']:row['unexplained_removed_field_paths'] for row in rows if row['unexplained_removed_field_paths']} == {}
