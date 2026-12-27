"""A file row is refused for a blank value the web form requires, and for a location name where a
location code is needed. A blank value would otherwise become a final intake with the blank."""
import csv
import json
import re

import pytest
from jinja2 import Environment
from jinja2.exceptions import UndefinedError
from test_file_import import BASE, ENVIRONMENTS, FORMS, PACKAGE, REPO, ROOT, render, section_columns

pytestmark = pytest.mark.skipif('cropsown' not in PACKAGE, reason='crop import')

# Column -> the label the web form shows for it.
PLANNING = {'land_id': 'Land ID', 'commodity': 'Crop'}
CULTIVATION = {'land_id': 'Land ID', 'commodity': 'Crop'}
SOWING = {'land_id': 'Land ID', 'commodity': 'Actual crop name', 'area_sown': 'Area sown (hectares)',
          'sowing_date': 'Sowing date'}
SOWING_CLUSTER = {'cluster_land_id': 'Land ID (cluster)', 'cluster_season': 'Season (cluster)'}
HARVEST = {'land_id': 'Land ID', 'commodity': 'Actual crop name', 'harvest_date': 'Harvest Date',
           'qty_harvested': 'Quantity Harvested (quintal)'}
HARVEST_CLUSTER = {'cluster_land_id': 'Land ID (cluster)'}

VALUES = {'land_id': 'L1', 'commodity': 'maize', 'area_sown': '1.5', 'sowing_date': '2026-06-01',
          'harvest_date': '2026-10-01', 'qty_harvested': '3', 'cluster_land_id': 'C1',
          'cluster_season': 'SEASON_MEHER', 'is_planning_record_created': 'no'}


def filled(*columns):
    return {**BASE, **{column: VALUES[column] for column in columns}}


INDEPENDENT = {
    'planning': (filled(*PLANNING), PLANNING),
    'cultivation': (filled(*CULTIVATION, 'is_planning_record_created'), CULTIVATION),
    'sowing': (filled(*SOWING), SOWING),
    'harvesting': (filled(*HARVEST), HARVEST),
}
# Planning and Cultivation carry clusters as child rows; Sowing and Harvest say it in cluster_status.
CLUSTERED = {
    'planning': ({**filled(*PLANNING), 'cluster_1_land_id': 'C1'}, PLANNING),
    'cultivation': ({**filled(*CULTIVATION, 'is_planning_record_created'), 'cluster_1_land_id': 'C1'}, CULTIVATION),
    'sowing': ({**filled(*SOWING_CLUSTER), 'cluster_status': 'CLUSTERED'}, SOWING_CLUSTER),
    'harvesting': ({**filled(*HARVEST_CLUSTER), 'cluster_status': 'CLUSTERED'}, HARVEST_CLUSTER),
}
BOTH = {
    'sowing': ({**filled(*SOWING, *SOWING_CLUSTER), 'cluster_status': 'CLUSTERED;INDEPENDENT'},
               {**SOWING, **SOWING_CLUSTER}),
    'harvesting': ({**filled(*HARVEST, *HARVEST_CLUSTER), 'cluster_status': 'CLUSTERED;INDEPENDENT'},
                   {**HARVEST, **HARVEST_CLUSTER}),
}


def missing_cases():
    for kind, rows in (('independent', INDEPENDENT), ('clustered', CLUSTERED), ('both', BOTH)):
        for form, (row, required) in rows.items():
            for column, label in required.items():
                yield pytest.param(form, row, column, label, id=f'{form}-{kind}-{column}')
    # A blank cluster_status is read as Independent; INDEPENDENT says it.
    for form in ('sowing', 'harvesting'):
        row, required = INDEPENDENT[form]
        for column, label in required.items():
            yield pytest.param(form, {**row, 'cluster_status': 'INDEPENDENT'}, column, label,
                               id=f'{form}-ticked-independent-{column}')


def refusal(form, row, undefined=ENVIRONMENTS[0]):
    with pytest.raises(UndefinedError) as refused:
        render(form, row, undefined)
    return str(refused.value)


@pytest.mark.parametrize('undefined', ENVIRONMENTS)
@pytest.mark.parametrize('form,row,column,label', missing_cases())
def test_a_blank_required_value_is_refused_in_the_words_of_the_form(form, row, column, label, undefined):
    render(form, row, undefined)
    assert refusal(form, {**row, column: '  '}, undefined) == f'{label} is required'
    assert refusal(form, {k: v for k, v in row.items() if k != column}, undefined) == f'{label} is required'


@pytest.mark.parametrize('form', FORMS)
def test_complete_independent_and_clustered_rows_are_accepted(form):
    for row, _ in (INDEPENDENT[form], CLUSTERED[form]):
        assert render(form, row)[FORMS[form]['details']]


@pytest.mark.parametrize('form', FORMS)
def test_the_labels_are_the_ones_the_web_form_shows(form):
    columns = section_columns()[FORMS[form]['details']]
    for _, required in (INDEPENDENT[form], CLUSTERED[form]):
        for column, label in required.items():
            assert columns[column]['widget-label'] == label, column


@pytest.mark.parametrize('form', FORMS)
@pytest.mark.parametrize('change,message', [
    ({'crop_year': ''}, 'Crop year is required'),
    ({'crop_year': '26'}, 'Crop year must be a four-digit year, got 26'),
    ({'production_season': ''}, 'Production season is required'),
])
def test_the_season_messages_use_the_words_of_the_form(form, change, message):
    assert refusal(form, {**INDEPENDENT[form][0], **change}) == message


@pytest.mark.parametrize('answer', ['yes', ''])
def test_cultivation_takes_the_crop_from_planning_unless_the_land_is_new(answer):
    # The web form requires Crop only when "Is planning record created?" is No.
    row = {**filled('land_id'), 'is_planning_record_created': answer}
    assert 'commodity' not in render('cultivation', row)['cs_cultivation_details'][0]


@pytest.mark.parametrize('form,group,message', [
    ('planning', {'cluster_2_name': 'Gara'}, 'Land ID is required for cluster 2'),
    ('cultivation', {'cluster_3_name': 'Gara'}, 'Land ID is required for cultivation cluster 3'),
    ('sowing', {'infestation_1_type': 'INFT_PEST'}, 'Land ID is required for infestation 1'),
])
def test_a_child_row_needs_its_land_id(form, group, message):
    assert refusal(form, {**INDEPENDENT[form][0], **group}) == message


LOCATION = ['region', 'zone', 'woreda', 'kebele']
CLUSTER_LOCATION = [f'cluster_{level}' for level in LOCATION]
LOCATION_COLUMNS = {
    'planning': LOCATION + [f'cluster_{n}_{level}' for n in (1, 2, 3) for level in LOCATION],
    'cultivation': LOCATION + [f'cluster_{n}_{level}' for n in (1, 2, 3) for level in LOCATION],
    'sowing': LOCATION + CLUSTER_LOCATION,
    'harvesting': LOCATION + CLUSTER_LOCATION,
}


def located(form, column, value):
    row = {**INDEPENDENT[form][0], column: value}
    if column[:9] in ('cluster_1', 'cluster_2', 'cluster_3'):
        row[column[:9] + '_land_id'] = 'C1'
    return row


@pytest.mark.parametrize('form,column', [(f, c) for f, columns in LOCATION_COLUMNS.items() for c in columns])
def test_a_location_name_is_refused_naming_the_column(form, column):
    label = column.split('_')[-1].capitalize()
    for name in ('Tigray', 'Semen Mirab', 'Kebele 01', 'Etang', 'ET'):
        assert refusal(form, located(form, column, name)) == (
            f'{label} needs the location code, not the name: column {column}, got {name}')


@pytest.mark.parametrize('form', FORMS)
@pytest.mark.parametrize('code', ['ET04', 'et0404', '100106', '40404888003', '040404888003', 'ET040404888003',
                                  '03113151299_pula_new', 'e'])
def test_every_shape_of_location_code_is_accepted(form, code):
    assert render(form, located(form, 'kebele', code))[FORMS[form]['details']][0]['kebele']


@pytest.mark.parametrize('form,column', [(f, c) for f, columns in LOCATION_COLUMNS.items() for c in columns
                                         if c.endswith('woreda')])
def test_the_woreda_coded_with_a_single_letter_is_accepted(form, column):
    # Odo Shakiso (Guji) has the code "e" in Master Data: one letter is a code, not a name.
    assert render(form, located(form, column, 'e'))[FORMS[form]['details']]


def test_a_planning_row_in_odo_shakiso_keeps_its_location():
    row = {**INDEPENDENT['planning'][0], 'region': 'ET04', 'zone': 'ET0414', 'woreda': 'e', 'kebele': '41405101001'}
    assert render('planning', row)['cs_planning_details'][0]['woreda'] == 'e'


@pytest.mark.parametrize('form', FORMS)
def test_no_location_code_of_the_lists_is_refused(form):
    # The ODK lists carry every Region, Zone, Woreda and Kebele code of Master Data. The template's
    # own check is run over them: a render for each of the 21,000 codes would take hours.
    template = (ROOT / 'templates' / f'crop_file_import_{form}_intake.j2').read_text(encoding='utf-8')
    macros = ''.join(re.search(rf'{{% macro {name}\(.*?{{% endmacro %}}', template, re.S).group(0)
                     for name in ('refuse', 'check_code'))
    codes = []
    for level in LOCATION:
        with open(REPO / 'odk/media/mds' / f'{level}.csv', encoding='utf-8-sig', newline='') as source:
            codes += [(level, row['name']) for row in csv.DictReader(source)]
    assert len(codes) > 20000
    check = Environment().from_string(macros + '{% for level, code in codes %}{{ check_code(level, code) }}{% endfor %}')
    assert not check.render(codes=codes).strip()


def test_a_location_name_is_refused_even_where_the_land_location_is_not_kept():
    # "Is planning record created?" yes keeps only the Land ID; a name is still not dropped unseen.
    for form in ('sowing', 'harvesting'):
        message = refusal(form, {**INDEPENDENT[form][0], 'is_land_recorded': 'yes', 'region': 'Tigray'})
        assert message.startswith('Region needs the location code')
