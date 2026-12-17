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
