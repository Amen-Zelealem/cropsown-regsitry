"""Master Data codes follow the Gen1 codes of the ETH-OAN pack (openg2p-data PR #94): what Crop Sown
offers and writes is the pack code, and the ODK template still reads the codes of earlier forms."""

import csv
import importlib.util
import pathlib
import re
from seed_rows import sections

ROOT = pathlib.Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_cropsown_extension"
REPO = pathlib.Path(__file__).resolve().parents[2]


def test_gender_is_the_gender_code_everywhere_crop_sown_sets_it():
    text = str(sections())
    assert not re.search(r"'value': '(MALE|FEMALE)'", text)
    assert re.search(r"'value': 'Male'", text) and re.search(r"'value': 'Female'", text)
    spec = importlib.util.spec_from_file_location("claims", ROOT / "register_domain" / "identity_claims.py")
    claims = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(claims)
    assert set(claims.CLAIM_MAPPING["gender"]["values"].values()) == {"Male", "Female"}


# --- The ODK transform stores the code the form sends: a pack code is never rewritten ------------

# Codes earlier forms sent, and the pack code each is stored as.
OLD_CODES = {'CROP_CATEGORY': {'CROPCAT_CEREAL': 'cereals',
                   'CROPCAT_OILSEED': 'oil_seeds',
                   'CROP_CATEGORY_1': 'cereals',
                   'CROP_CATEGORY_10': 'CROPCAT_OTHER',
                   'CROP_CATEGORY_2': 'CROPCAT_FOOD_LEGUME',
                   'CROP_CATEGORY_3': 'oil_seeds',
                   'CROP_CATEGORY_5': 'CROPCAT_ROOT_TUBER',
                   'CROP_CATEGORY_6': 'CROPCAT_FRUIT_VEGETABLE',
                   'CROP_CATEGORY_7': 'CROPCAT_FORAGE_PASTURE'},
 'CROP_COMMODITY': {'CROP_COMMODITY_1': 'maize',
                    'CROP_COMMODITY_10': 'finger_millet',
                    'CROP_COMMODITY_100': 'CROP_PANICUM_MAXIMUM',
                    'CROP_COMMODITY_101': 'CROP_LUPIN',
                    'CROP_COMMODITY_102': 'CROP_ALFALFA',
                    'CROP_COMMODITY_103': 'CROP_PENNISETUM_SPHACELATUM',
                    'CROP_COMMODITY_104': 'CROP_PERENNIAL_GRASS',
                    'CROP_COMMODITY_105': 'CROP_DESHO_GRASS',
                    'CROP_COMMODITY_106': 'CROP_NAPIER_GRASS',
                    'CROP_COMMODITY_107': 'CROP_LOCAL_FORAGE_LEGUME',
                    'CROP_COMMODITY_108': 'CROP_MULBERRY',
                    'CROP_COMMODITY_109': 'CROP_COTTON',
                    'CROP_COMMODITY_110': 'CROP_KENAF',
                    'CROP_COMMODITY_111': 'CROP_SUGARCANE',
                    'CROP_COMMODITY_112': 'coffee',
                    'CROP_COMMODITY_113': 'CROP_TOBACCO',
                    'CROP_COMMODITY_114': 'CROP_ADZUKI_BEAN',
                    'CROP_COMMODITY_115': 'CROP_LIMA_BEAN',
                    'CROP_COMMODITY_116': 'CROP_LETTUCE',
                    'CROP_COMMODITY_117': 'CROP_WATERMELON',
                    'CROP_COMMODITY_118': 'CROP_MUSKMELON',
                    'CROP_COMMODITY_119': 'CROP_BROCCOLI',
                    'CROP_COMMODITY_12': 'CROP_TRITICALE',
                    'CROP_COMMODITY_120': 'CROP_CAULIFLOWER',
                    'CROP_COMMODITY_121': 'CROP_SNAP_PEA',
                    'CROP_COMMODITY_122': 'CROP_SNOW_PEA',
                    'CROP_COMMODITY_123': 'CROP_SWEET_CORN',
                    'CROP_COMMODITY_124': 'korerima',
                    'CROP_COMMODITY_125': 'CROP_ROSE',
                    'CROP_COMMODITY_126': 'CROP_BRACHIARIA',
                    'CROP_COMMODITY_127': 'CROP_SORGHUM_FORAGE',
                    'CROP_COMMODITY_128': 'CROP_FORAGE_SOYABEAN',
                    'CROP_COMMODITY_129': 'CROP_CACAO',
                    'CROP_COMMODITY_13': 'CROP_EMMER_WHEAT',
                    'CROP_COMMODITY_132': 'CROP_ETHIOPIAN_MUSTARD',
                    'CROP_COMMODITY_133': 'CROP_AMARANTH',
                    'CROP_COMMODITY_134': 'CROP_BLACK_CUMIN',
                    'CROP_COMMODITY_135': 'CROP_COMMON_BEAN',
                    'CROP_COMMODITY_136': 'CROP_CUCUMBER',
                    'CROP_COMMODITY_137': 'CROP_EGGPLANT',
                    'CROP_COMMODITY_138': 'CROP_FIG',
                    'CROP_COMMODITY_139': 'CROP_FINE_BUSH_BEAN',
                    'CROP_COMMODITY_14': 'CROP_BUCKWHEAT',
                    'CROP_COMMODITY_140': 'CROP_GREEN_COURGETTE',
                    'CROP_COMMODITY_141': 'CROP_JAPANESE_MINT',
                    'CROP_COMMODITY_142': 'CROP_LEMON_SCENTED_EUCALYPTUS',
                    'CROP_COMMODITY_143': 'CROP_PAK_CHOI',
                    'CROP_COMMODITY_144': 'CROP_PALMAROSA',
                    'CROP_COMMODITY_145': 'papaya',
                    'CROP_COMMODITY_146': 'CROP_PEACH',
                    'CROP_COMMODITY_147': 'CROP_PEPPERMINT',
                    'CROP_COMMODITY_148': 'CROP_RED_BEET',
                    'CROP_COMMODITY_149': 'CROP_ROSEMARY',
                    'CROP_COMMODITY_15': 'CROP_PEARL_MILLET',
                    'CROP_COMMODITY_150': 'CROP_SNAP_BEAN',
                    'CROP_COMMODITY_151': 'CROP_WHITE_CUMIN',
                    'CROP_COMMODITY_152': 'CROP_YELLOW_COURGETTE',
                    'CROP_COMMODITY_153': 'CROP_ZIZIPHUS',
                    'CROP_COMMODITY_16': 'CROP_FOXTAIL_MILLET',
                    'CROP_COMMODITY_17': 'CROP_QUINOA',
                    'CROP_COMMODITY_18': 'CROP_FOOD_OAT',
                    'CROP_COMMODITY_19': 'faba_bean',
                    'CROP_COMMODITY_2': 'CROP_BREAD_WHEAT',
                    'CROP_COMMODITY_20': 'field_pea',
                    'CROP_COMMODITY_21': 'CROP_DEKOKO',
                    'CROP_COMMODITY_22': 'chickpea',
                    'CROP_COMMODITY_23': 'CROP_COWPEA',
                    'CROP_COMMODITY_24': 'lentil',
                    'CROP_COMMODITY_25': 'haricot_bean',
                    'CROP_COMMODITY_26': 'soybean',
                    'CROP_COMMODITY_27': 'CROP_GRASS_PEA',
                    'CROP_COMMODITY_28': 'CROP_MUNG_BEAN',
                    'CROP_COMMODITY_29': 'fenugreek',
                    'CROP_COMMODITY_3': 'CROP_DURUM_WHEAT',
                    'CROP_COMMODITY_30': 'nug',
                    'CROP_COMMODITY_31': 'CROP_LINSEED',
                    'CROP_COMMODITY_32': 'CROP_RAPESEED',
                    'CROP_COMMODITY_33': 'sesame',
                    'CROP_COMMODITY_34': 'CROP_GROUNDNUT',
                    'CROP_COMMODITY_35': 'sunflower',
                    'CROP_COMMODITY_36': 'CROP_SAFFLOWER',
                    'CROP_COMMODITY_37': 'CROP_VERNONIA',
                    'CROP_COMMODITY_38': 'CROP_CASTOR',
                    'CROP_COMMODITY_39': 'CROP_CAMELINA',
                    'CROP_COMMODITY_4': 'food_barley',
                    'CROP_COMMODITY_40': 'potato',
                    'CROP_COMMODITY_41': 'sweet_potato',
                    'CROP_COMMODITY_42': 'taro',
                    'CROP_COMMODITY_43': 'cassava',
                    'CROP_COMMODITY_44': 'enset',
                    'CROP_COMMODITY_45': 'yam',
                    'CROP_COMMODITY_46': 'tomato',
                    'CROP_COMMODITY_47': 'garlic',
                    'CROP_COMMODITY_48': 'onion',
                    'CROP_COMMODITY_49': 'shallot',
                    'CROP_COMMODITY_5': 'malt_barley',
                    'CROP_COMMODITY_50': 'pepper',
                    'CROP_COMMODITY_51': 'cabbage',
                    'CROP_COMMODITY_52': 'carrot',
                    'CROP_COMMODITY_53': 'CROP_OKRA',
                    'CROP_COMMODITY_54': 'CROP_ANCHOTE',
                    'CROP_COMMODITY_55': 'CROP_SUMMER_SQUASH',
                    'CROP_COMMODITY_56': 'CROP_SUMMARSQUASH',
                    'CROP_COMMODITY_57': 'CROP_CORIANDER',
                    'CROP_COMMODITY_58': 'black_pepper',
                    'CROP_COMMODITY_59': 'ginger',
                    'CROP_COMMODITY_6': 'teff',
                    'CROP_COMMODITY_60': 'turmeric',
                    'CROP_COMMODITY_61': 'cardamom',
                    'CROP_COMMODITY_62': 'CROP_SWEET_ANNIE',
                    'CROP_COMMODITY_63': 'CROP_CITRONELLA_GRASS',
                    'CROP_COMMODITY_64': 'CROP_PYRETHRUM',
                    'CROP_COMMODITY_65': 'cumin',
                    'CROP_COMMODITY_66': 'CROP_LEMONGRASS',
                    'CROP_COMMODITY_67': 'CROP_SPEARMINT',
                    'CROP_COMMODITY_68': 'CROP_SPANISH_MINT',
                    'CROP_COMMODITY_69': 'CROP_AFRICAN_MARIGOLD',
                    'CROP_COMMODITY_7': 'sorghum',
                    'CROP_COMMODITY_70': 'CROP_GERANIUM',
                    'CROP_COMMODITY_71': 'CROP_CHAMOMILE',
                    'CROP_COMMODITY_72': 'CROP_LEMON_VERBENA',
                    'CROP_COMMODITY_73': 'CROP_STEVIA',
                    'CROP_COMMODITY_74': 'CROP_HIBISCUS',
                    'CROP_COMMODITY_75': 'CROP_LAVENDER',
                    'CROP_COMMODITY_76': 'CROP_MARJORAM_OREGANO',
                    'CROP_COMMODITY_77': 'CROP_SAGE',
                    'CROP_COMMODITY_78': 'CROP_VANILLA',
                    'CROP_COMMODITY_79': 'CROP_BASIL',
                    'CROP_COMMODITY_8': 'CROP_MILLET',
                    'CROP_COMMODITY_80': 'banana',
                    'CROP_COMMODITY_81': 'mango',
                    'CROP_COMMODITY_82': 'pineapple',
                    'CROP_COMMODITY_83': 'CROP_WINE_GRAPE',
                    'CROP_COMMODITY_84': 'avocado',
                    'CROP_COMMODITY_85': 'CROP_DATE_PALM',
                    'CROP_COMMODITY_86': 'CROP_TREE_LUCERNE',
                    'CROP_COMMODITY_87': 'CROP_ELEPHANT_GRASS',
                    'CROP_COMMODITY_88': 'CROP_RHODE',
                    'CROP_COMMODITY_89': 'CROP_PANICUM',
                    'CROP_COMMODITY_9': 'rice',
                    'CROP_COMMODITY_90': 'CROP_DOLICOS_LABLAB',
                    'CROP_COMMODITY_91': 'CROP_PHALARIES',
                    'CROP_COMMODITY_92': 'CROP_TRIFOLIUM',
                    'CROP_COMMODITY_93': 'CROP_VETCH',
                    'CROP_COMMODITY_94': 'CROP_COW_PEA_FORAGE',
                    'CROP_COMMODITY_95': 'CROP_ANDROPOGON',
                    'CROP_COMMODITY_96': 'CROP_PIGEON_PEA',
                    'CROP_COMMODITY_97': 'CROP_OAT',
                    'CROP_COMMODITY_98': 'CROP_SESBANIA',
                    'CROP_COMMODITY_99': 'CROP_PENNISETUM_POLYSTACHION'},
 'CROP_DISEASE': {'ANTHRACNOSE': 'anthracnose',
                  'DOWNY_MILDEW': 'downy_mildew',
                  'POWDERY_MILDEW': 'powdery_mildew',
                  'ROOT_ROT': 'root_rot',
                  'RUST': 'rust',
                  'WILT': 'wilt'}}


def _template():
    from jinja2 import Environment
    text = (ROOT / "templates" / "odk_to_crop_intake.j2").read_text(encoding="utf-8")
    return Environment().from_string(text)


IDENTITY = {"farmer_identity": {"farmer_id": "FR-000000000001", "fayda_id": "001234567890"},
            "production_season_info": {"crop_year": "2026", "production_season": "SEASON_MEHER"}}


def _planned(template, crop, category=""):
    import json
    out = json.loads(template.render(expanded={**IDENTITY, "planning": [
        {"land_info_id": "L1", "crop_name_id": crop, "crop_category_id": category}]}))
    row = out["cs_planning_details"][0]
    return row["commodity"], row["crop_category"]


def _crop_list():
    with open(REPO / "odk" / "media" / "mds" / "crop_name.csv", encoding="utf-8", newline="") as fh:
        return [(r[0], r[2]) for r in list(csv.reader(fh))[1:]]


def test_every_crop_the_form_offers_is_stored_as_that_code():
    template = _template()
    rows = _crop_list()
    assert rows
    for crop, category in rows:
        assert _planned(template, crop, category) == (crop, category), crop


def test_old_form_crop_and_category_codes_are_stored_as_pack_codes():
    template = _template()
    crops = {c for c, _ in _crop_list()}
    categories = {cat for _, cat in _crop_list()} | {"CROPCAT_OTHER"}
    for code, new in OLD_CODES["CROP_COMMODITY"].items():
        assert _planned(template, code)[0] == new and new in crops, code
    for code, new in OLD_CODES["CROP_CATEGORY"].items():
        assert _planned(template, "teff", code)[1] == new and new in categories, code
    assert _planned(template, "Maize")[0] == "maize" and _planned(template, "CROP_TEFF")[0] == "teff"


def test_disease_type_keeps_the_pack_code_and_reads_an_old_one():
    import json
    template = _template()

    def disease(value):
        out = json.loads(template.render(expanded={**IDENTITY, "sowing_details": [{"land_info_id": "L1"}],
                                                   "infestation_incidents": [{"infestation_land_info_id": "L1",
                                                                              "disease": {"disease_type": value}}]}))
        return out["cs_infestation_details"][0]["disease_type"]

    for old, new in OLD_CODES["CROP_DISEASE"].items():
        assert disease(new) == new and disease(old) == new
    assert disease("alternaria_leaf_blight") == "alternaria_leaf_blight"
