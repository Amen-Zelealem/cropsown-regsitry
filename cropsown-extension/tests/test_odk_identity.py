"""ODK identity remains a typed reference; domain observations remain domain-owned."""
import importlib
import json
import os
from pathlib import Path

import pytest
from jinja2 import ChainableUndefined, Environment, Undefined
from jinja2.exceptions import UndefinedError

PACKAGE=os.environ.get('REGISTRY_EXTENSION_MODULE','openg2p_registry_cropsown_extension')
ROOT=Path(importlib.import_module(PACKAGE).__file__).parent
IS_CROP='cropsown' in PACKAGE


@pytest.mark.parametrize('identifier,field', [('0000123456789012','fayda_fan_id')])
@pytest.mark.parametrize('stage',['planning','cult_land_prep','sowing_details','harvesting'] if IS_CROP else ['livestock'])
def test_odk_one_identifier_is_split_without_importing_farmer_profile(identifier,field,stage):
    identity={'farmer_id':'FR-0000000001','fayda_id':identifier,'farmer_name':'Untrusted',
              'first_name':'Untrusted','gender':'OTHER','mobile_number':'Untrusted'}
    if IS_CROP:
        data={'farmer_identity':identity,'production_season_info':{'crop_year':'2026','production_season':'meher'},
              stage:[{}] if stage!='harvesting' else {}, 'address_info':{'woreda_id':'holding-woreda'}}
        template='odk_to_crop_intake.j2';section='crop_farmer_lookup'
    else:
        data={'farmer':identity,'location':{'location_source':'mds','region_code':'ET01',
              'zone_code':'ET0101','woreda_code':'ET010101','kebele_code':'ET010101101001'},
              'livestock':[{'species_id':'cattle','breed':'local','gender':'female',
                            'primary_identifier':'ANIMAL-001','date_of_birth':'2020-01-01'}]}
        template='ls_odk_transform.j2';section='ls_livestock_record'
    result=json.loads(Environment().from_string((ROOT/'templates'/template).read_text(encoding='utf-8')).render(expanded=data))
    root=result[section][0]
    assert root['farmer_id']=='FR-0000000001'
    assert root[field]==identifier
    assert 'fayda_fin' not in root
    assert not any(name in result for name in ['ls_farmer_identity','ls_farmer_location','cs_farmer_identity'])
    assert not {'farmer_name','first_name','middle_name','last_name','mobile_number','date_of_birth','gender'} & set(root)
    assert 'Untrusted' not in json.dumps(result)
    if IS_CROP:
        assert 'crop_year' not in root and 'production_season' not in root
        season=result['cs_intake_season' if stage=='planning' else 'cs_common_intake_season'][0]
        assert season['crop_year']=='2026'
        assert season['production_season']=='SEASON_MEHER'
    if not IS_CROP:
        assert result['ls_livestock_location'][0]['woreda_id']=='ET010101'
        assert len(result['ls_animal_details'])==1
        assert result['ls_animal_details'][0]['species']=='LIVESTOCK_SPECIES_CATTLE'
        assert result['ls_animal_details'][0]['gender']=='FEMALE'
        assert result['ls_animal_details'][0]['date_of_birth']=='2020-01-01'


@pytest.mark.parametrize('value,expected', [('belg','SEASON_BELG'),('meher','SEASON_MEHER'),
    ('irrigation','SEASON_IRRIGATION'),('SEASON_MEHER','SEASON_MEHER'),('bega','BEGA')])
def test_odk_season_uses_mds_codes_without_reinterpreting_unsupported_bega(value, expected):
    template = (ROOT/'templates'/'odk_to_crop_intake.j2').read_text(encoding='utf-8')
    result=json.loads(Environment().from_string(template).render(expanded={
        'planning':[{}], 'farmer_identity':{'farmer_id':'FR-0000000001','fayda_id':'0000123456789012'},
        'production_season_info':{'crop_year':'2026','production_season':value}}))
    assert result['cs_intake_season'][0]['production_season']==expected


@pytest.mark.parametrize('stage',['planning','cult_land_prep','sowing_details','harvesting'])
def test_odk_crop_year_is_text_even_when_central_sends_a_number(stage):
    """ODK Central returns an int question as a JSON number; the crop year column is text."""
    template=(ROOT/'templates'/'odk_to_crop_intake.j2').read_text(encoding='utf-8')
    result=json.loads(Environment().from_string(template).render(expanded={
        stage:[{}] if stage!='harvesting' else {},
        'farmer_identity':{'farmer_id':'FR-0000000001','fayda_id':'0000123456789012'},
        'production_season_info':{'crop_year':2026,'production_season':'SEASON_MEHER'}}))
    season=result['cs_intake_season' if stage=='planning' else 'cs_common_intake_season'][0]
    assert season['crop_year']=='2026'


def test_odk_infestation_types_use_the_pack_codes():
    template=(ROOT/'templates'/'odk_to_crop_intake.j2').read_text(encoding='utf-8')
    result=json.loads(Environment().from_string(template).render(expanded={
        'sowing_details':[{}],
        'farmer_identity':{'farmer_id':'FR-0000000001','fayda_id':'0000123456789012'},
        'production_season_info':{'crop_year':2026,'production_season':'SEASON_MEHER'},
        'infestation_incidents':[{'infestation_land_info_id':'L1','infestation_type_ids':'pest weed disease'}]}))
    assert 'INFESTATION_TYPE_PEST' not in json.dumps(result)
    assert {'INFT_PEST','INFT_WEED','INFT_DISEASE'} <= set(json.dumps(result).replace('"',' ').replace('[',' ').replace(']',' ').replace(',',' ').split())


INBOUND = {
    'odk_to_crop_intake.j2': lambda farmer_id: {'farmer_identity': {'farmer_id': farmer_id, 'fayda_id': '0000123456789012'}, 'planning': [{}],
                                             'production_season_info': {'crop_year': '2026', 'production_season': 'SEASON_MEHER'}},
    'dci_to_openg2p_cropsown.json.j2': lambda farmer_id: {'crop_sown_details': {'farmer_info': {'farmer_id': farmer_id}}},
}
READABLE = 'Farmer ID must be FR- plus 10 digits'


def render_inbound(template, farmer_id, undefined):
    source = (ROOT / 'templates' / template).read_text(encoding='utf-8')
    return json.loads(Environment(undefined=undefined).from_string(source).render(expanded=INBOUND[template](farmer_id)))


@pytest.mark.skipif(not IS_CROP, reason='crop templates')
@pytest.mark.parametrize('undefined', [Undefined, ChainableUndefined])
@pytest.mark.parametrize('template', sorted(INBOUND))
def test_inbound_templates_take_a_ten_digit_farmer_id_and_a_missing_one(template, undefined):
    assert render_inbound(template, 'FR-0000000001', undefined)
    assert render_inbound(template, '', undefined)


@pytest.mark.skipif(not IS_CROP, reason='crop templates')
@pytest.mark.parametrize('undefined', [Undefined, ChainableUndefined])
@pytest.mark.parametrize('farmer_id', ['FR-123456789012', 'FR-123456789'])
@pytest.mark.parametrize('template', sorted(INBOUND))
def test_inbound_templates_refuse_other_lengths_with_the_readable_message(template, farmer_id, undefined):
    with pytest.raises(UndefinedError) as refused:
        render_inbound(template, farmer_id, undefined)
    assert str(refused.value) == READABLE


def _identity_only(identity):
    data={'farmer_identity':identity,'production_season_info':{'crop_year':'2026','production_season':'meher'},
          'planning':[{}],'address_info':{'woreda_id':'holding-woreda'}}
    template=(ROOT/'templates'/'odk_to_crop_intake.j2').read_text(encoding='utf-8')
    return json.loads(Environment().from_string(template).render(expanded=data))['crop_farmer_lookup'][0]


@pytest.mark.skipif(not IS_CROP,reason='Crop identity')
def test_odk_either_the_farmer_id_or_the_fan_is_enough():
    fan=_identity_only({'fayda_id':'0000123456789012'})
    assert fan['farmer_id'] is None and fan['fayda_fan_id']=='0000123456789012' and fan['record_name']=='0000123456789012'
    farmer=_identity_only({'farmer_id':'FR-0000000001'})
    assert farmer['farmer_id']=='FR-0000000001' and farmer['fayda_fan_id'] is None and farmer['record_name']=='FR-0000000001'


@pytest.mark.skipif(not IS_CROP,reason='Crop identity')
@pytest.mark.parametrize('identity,message',[
    ({'farmer_id':'FR-0000000001','fayda_id':'001234567890'},'Fayda Alias Number \\(FAN\\) must be 16 digits'),
    ({'fayda_id':'12345'},'Fayda Alias Number \\(FAN\\) must be 16 digits'),
    ({},'Enter either the Farmer ID or the Fayda Alias Number'),
])
def test_odk_a_12_digit_number_or_no_id_is_refused_in_plain_words(identity,message):
    with pytest.raises(UndefinedError,match=message) as caught:
        _identity_only(identity)
    assert 'FIN' not in str(caught.value)


@pytest.mark.skipif(not IS_CROP, reason='crop templates')
def test_dci_record_name_is_the_farmer_id_or_the_fan_never_the_name():
    source = (ROOT / 'templates' / 'dci_to_openg2p_cropsown.json.j2').read_text(encoding='utf-8')
    def name(farmer_info):
        expanded = {'crop_sown_details': {'production_year': '2026', 'farmer_info': farmer_info}}
        return json.loads(Environment(undefined=Undefined).from_string(source).render(expanded=expanded))['cs_cropsown_record'][0]['record_name']
    person = {'demographic_info': {'name': {'given_name': 'Abebe', 'surname': 'Kebede'},
                                   'identifier': {'identifier_value': '0000123456789012'}}}
    assert name({**person, 'farmer_id': 'FR-0000000001'}) == 'FR-0000000001'
    assert name(person) == '0000123456789012'
    assert 'Abebe' not in name(person) and '2026' not in name(person)
