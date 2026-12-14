"""The Crop sown record's first tab is named "Farmer details" (label key cropsown_record_tab)."""
import json

from seed_rows import rows


def test_the_record_tab_is_named_farmer_details_in_every_language():
    languages = rows("registry_languages")
    assert {r["language_code"] for r in languages} == {"en", "am", "om", "ti"}
    for row in languages:
        assert json.loads(row["domain_translation"])["cropsown_record_tab"] == "Farmer details", row["language_code"]
