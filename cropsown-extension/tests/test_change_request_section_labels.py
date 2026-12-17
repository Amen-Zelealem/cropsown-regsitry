"""Change request cards and headers translate the section mnemonic."""

import json
from pathlib import Path

from seed_rows import rows


def test_record_header_mnemonics_have_labels_in_every_seeded_language():
    header_ids = {"cropsown_farmer_record_header", "cropsown_record_header"}
    keys = {
        row["section_mnemonic"]
        for row in rows("g2p_register_sections")
        if row["section_id"] in header_ids
    }
    assert keys == {"cs_farmer_record_header", "cs_record_header"}

    domain_file = Path(__file__).resolve().parents[2] / "translation/domain.json"
    english = json.loads(domain_file.read_text(encoding="utf-8"))
    for key in keys:
        assert english[key] == "Record status"

    languages = rows("registry_languages")
    assert {"am", "en", "om", "ti"} <= {row["language_code"] for row in languages}
    for row in languages:
        messages = json.loads(row["domain_translation"])
        for key in keys:
            assert messages[key] == messages["record_status"], (row["language_code"], key)


def test_crop_record_section_mnemonics_read_as_words_in_every_seeded_language():
    """The change request list and card print the section mnemonic through the translations."""
    sections = {
        "cs_cluster_details": "cs_cluster_details_table",
        "cs_cultivation_details": "cs_cultivation_details_table",
        "cs_harvest_details": "cs_harvest_details_table",
        "cs_infestation_details": "cs_infestation_details_table",
        "cs_planning_details": "cs_planning_details_table",
        "cs_production_details": "cs_production_details_table",
        "cs_sowing_details": "cs_sowing_details_table",
    }
    seeded = {row["section_mnemonic"] for row in rows("g2p_register_sections")}
    assert set(sections) <= seeded

    domain_file = Path(__file__).resolve().parents[2] / "translation/domain.json"
    english = json.loads(domain_file.read_text(encoding="utf-8"))
    for key, table_key in sections.items():
        assert english[key] == english[table_key]

    for row in rows("registry_languages"):
        messages = json.loads(row["domain_translation"])
        for key, table_key in sections.items():
            assert messages[key] == messages[table_key], (row["language_code"], key)


def test_sections_without_localized_wording_show_the_english_label_in_every_language():
    """Until the localization owner supplies wording, am, om and ti carry the English label, never a raw key."""
    keys = ["cs_cultivation_cluster_details", "cs_survey_personnel", "cs_farmer_contact",
            "cs_farmer_personal", "cs_farmer_location", "cs_farmer_socio_economic"]
    seeded = {row["section_mnemonic"] for row in rows("g2p_register_sections")}
    assert set(keys) <= seeded

    domain_file = Path(__file__).resolve().parents[2] / "translation/domain.json"
    english = json.loads(domain_file.read_text(encoding="utf-8"))
    for row in rows("registry_languages"):
        messages = json.loads(row["domain_translation"])
        for key in keys:
            assert messages[key] == english[key], (row["language_code"], key)
            assert messages[key] and "_" not in messages[key]
