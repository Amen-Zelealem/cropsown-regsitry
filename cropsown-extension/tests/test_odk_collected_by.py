"""The ODK account that sent a form is the surveyor (da_name) of a row where none was typed.

The crop record's Enumeration tab shows da_name as "Collected by".
"""
import importlib
import json
import os
from functools import cache
from pathlib import Path

import pytest
from jinja2 import Environment

PACKAGE = os.environ.get('REGISTRY_EXTENSION_MODULE', 'openg2p_registry_cropsown_extension')
ROOT = Path(importlib.import_module(PACKAGE).__file__).parent
SENDER = 'Abebe Kebede'

# stage: (repeat of the form, section of its rows, section of its cluster rows)
STAGES = {
    'planning': ('cs_planning_details', 'cs_cluster_details'),
    'cult_land_prep': ('cs_cultivation_details', 'cs_cultivation_cluster_details'),
    'sowing_details': ('cs_sowing_details', None),
    'harvesting': ('cs_harvest_details', None),
}
ROWS = [(stage, section) for stage, found in STAGES.items() for section in found if section]


@cache
def template():
    return Environment().from_string((ROOT / 'templates' / 'odk_to_crop_intake.j2').read_text(encoding='utf-8'))


def render(stage, row=None, cluster=None, **data):
    answers = {**(row or {})}
    if STAGES[stage][1]:
        answers['cluster_information'] = [{'cluster_land_info_id': 'C1', **(cluster or {})}]
    return json.loads(template().render(expanded={
        'farmer_identity': {'farmer_id': 'FR-0000000001'},
        'production_season_info': {'crop_year': '2026', 'production_season': 'meher'},
        stage: [answers], **data}))


def sent_by(name):
    return {'__system': {'submissionDate': '2026-12-19T11:44:47Z', 'submitterName': name}}


@pytest.mark.parametrize(('stage', 'section'), ROWS)
def test_the_sender_fills_an_empty_surveyor(stage, section):
    assert render(stage, **sent_by(f' {SENDER} '))[section][0]['da_name'] == SENDER
    blank = {'surveyor_name': '  '}
    assert render(stage, blank, blank, **sent_by(SENDER))[section][0]['da_name'] == SENDER


@pytest.mark.parametrize(('stage', 'section'), ROWS)
def test_a_typed_surveyor_is_kept(stage, section):
    typed = {'surveyor_name': 'Hana Tesfaye'}
    assert render(stage, typed, typed, **sent_by(SENDER))[section][0]['da_name'] == 'Hana Tesfaye'


@pytest.mark.parametrize('stage', ['planning', 'cult_land_prep'])
def test_a_surveyor_typed_for_the_cluster_only_is_kept(stage):
    section, clusters = STAGES[stage]
    sent = render(stage, cluster={'cluster_surveyor_name': 'Hana Tesfaye'}, **sent_by(SENDER))
    assert (sent[section][0]['da_name'], sent[clusters][0]['da_name']) == (SENDER, 'Hana Tesfaye')


def test_a_surveyor_typed_once_for_the_whole_harvest_form_is_kept():
    sent = render('harvesting', survey_personnel={'surveyor_name': 'Hana Tesfaye'}, **sent_by(SENDER))
    assert sent['cs_harvest_details'][0]['da_name'] == 'Hana Tesfaye'


@pytest.mark.parametrize(('stage', 'section'), ROWS)
@pytest.mark.parametrize('system', [{}, {'__system': {}}, sent_by(None), sent_by(''), sent_by('  ')])
def test_without_a_sender_the_surveyor_stays_empty(stage, section, system):
    assert render(stage, **system)[section][0]['da_name'] == ''


@pytest.mark.parametrize('name', [
    SENDER, 'አበበ ከበደ', 'Haile-Mariam', "Re'esa", 'Re’esa', 'x' * 100,
    'x' * 101, 'da.adama', 'DA 12', 'da_adama', 'da@example.org', '-', "'", 'Abebe\tKebede', 'Abebe "K"'])
def test_a_filled_name_is_one_the_registry_accepts(name):
    """A sender's account name must never be the reason a form is refused."""
    rules = importlib.import_module(f'{PACKAGE}.register_domain.services.field_rules')
    accepted = rules.name_issue(name, 'da_name') is None
    for stage, found in STAGES.items():
        sent = render(stage, **sent_by(name))
        for section in filter(None, found):
            assert sent[section][0]['da_name'] == (name if accepted else ''), section
