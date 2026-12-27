"""Every translation key seeded in English has wording in Amharic, Afaan Oromoo and Tigrinya.

A key with no entry, or an Amharic or Tigrinya entry with no Ethiopic letters, leaves
English on the screen when the portal language is switched.
"""
import json
import re

from seed_rows import rows

ETHIOPIC = re.compile("[\u1200-\u139f]")
LATIN_WORD = re.compile("[a-z]{2}")
# Upper case keys are master data codes. Product names and codes are written in Latin script everywhere.
NAMES = re.compile(r"^[A-Z0-9_]+$")

# Pesticide names, kept as printed on the product.
PRODUCT_NAMES = {
    "2,4-D + metsulfuron", "2,4-D amine", "Abamectin", "Acephate", "Acifluorfen", "Alachlor",
    "Aluminium phosphide", "Aminopyralid", "Antimycin A", "Atrazine", "Avitrol", "Azoxystrobin", "Bentazon",
    "Bifenazate", "Bifenthrin", "Bispyribac sodium", "Brodifacoum", "Bromadiolone", "Bromoxynil", "Butachlor",
    "Cadusafos", "Captan", "Carbendazim", "Carbofuran", "Carfentrazone", "Chlorpyrifos", "Clodinafop",
    "Clofentezine", "Clomazone", "Clopyralid", "Coumatetralyl", "Cycloxydim", "Cypermethrin", "Deltamethrin",
    "Dicamba", "Dicofol", "Difethialone", "Diquat", "Endothall", "Ethoprophos", "Ethoxysulfuron", "Fenamiphos",
    "Fenoxaprop", "Fipronil", "Flocoumafen", "Fluazifop", "Fluchloralin", "Flumetsulam", "Flumioxazin",
    "Fluopyram", "Fluridone", "Fluroxypyr", "Glufosinate", "Glyphosate", "Halosulfuron methyl", "Haloxyfop",
    "Hexaconazole", "Hexaflumuron", "Hexythiazox", "Imazapyr", "Imazethapyr", "Imazosulfuron", "Imidacloprid",
    "Iprodione", "Isoproturon", "Isoxaflutole", "Kasugamycin", "Lambda-cyhalothrin", "Malathion", "Mancozeb",
    "Metaldehyde", "Methiocarb", "Metolachlor", "Metribuzin", "Metsulfuron", "Metsulfuron methyl",
    "Niclosamide", "Oxamyl", "Oxyfluorfen", "Oxytetracycline", "Paraquat", "Pendimethalin", "Penoxsulam",
    "Permethrin", "Picloram", "Pinoxaden", "Pretilachlor", "Propaquizafop", "Propargite", "Propiconazole",
    "Pyraflufen", "Pyrazosulfuron", "Quizalofop", "Rotenone", "Sethoxydim", "Simazine", "Spinosad",
    "Spiromesifen", "Starlicide", "Streptomycin", "Tebuconazole", "Tembotrione", "Thiamethoxam", "Thiram",
    "Tralkoxydim", "Triclopyr", "Trifluralin", "Validamycin", "Virus-X", "Warfarin", "Zinc phosphide",
}
# Strings on the Form Submissions and Tasks pages and the Farmer and cultivation cluster sections.
PAGE_KEYS = (
    "create_new_submission", "source", "updated_at", "finalised_at", "approved_by", "approved_at",
    "tasks", "tasks_intake", "register", "section", "assignee", "assignee_name", "kind",
    "decision_action", "completed_at", "created_at", "status", "open", "claimed", "completed", "cancelled",
    "Planned crop area (hectares)", "Meher (main rains)", "Teff", "Farmer lookup", "Production season",
    "Crop location", "cs_cultivation_cluster_details", "cs_survey_personnel", "cs_farmer_contact",
    "cs_farmer_personal", "cs_farmer_location", "cs_farmer_socio_economic",
)


def flat(node, prefix=""):
    found = {}
    for key, value in node.items():
        if isinstance(value, dict):
            found.update(flat(value, prefix + key + "."))
        else:
            found[prefix + key] = value
    return found


def translations(column):
    return {r["language_code"]: flat(json.loads(r[column])) for r in rows("registry_languages")}


def test_every_english_key_exists_in_every_language():
    for column in ("core_translation", "domain_translation"):
        seeded = translations(column)
        for code in ("am", "om", "ti"):
            missing = sorted(set(seeded["en"]) - set(seeded[code]))
            assert not missing, (column, code, missing)


def test_field_and_option_labels_are_written_in_the_language():
    seeded = translations("domain_translation")
    english = seeded["en"]
    for code in ("am", "ti"):
        untranslated = sorted(
            key for key, text in english.items()
            if seeded[code][key] == text and LATIN_WORD.search(text) and not NAMES.match(key)
            and text not in PRODUCT_NAMES)
        assert not untranslated, (code, untranslated)


def test_submission_and_task_pages_are_translated():
    seeded = {code: {**core, **translations("domain_translation")[code]}
              for code, core in translations("core_translation").items()}
    for key in PAGE_KEYS:
        for code in ("am", "ti"):
            assert ETHIOPIC.search(seeded[code][key]), (code, key, seeded[code][key])
        assert seeded["om"][key] != seeded["en"][key], (key, seeded["om"][key])
