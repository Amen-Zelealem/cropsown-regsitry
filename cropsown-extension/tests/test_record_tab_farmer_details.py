"""The Crop sown record's first tab is named "Farmer details" (label key cropsown_record_tab) and localized."""
import json

from seed_rows import rows


def test_the_record_tab_is_named_farmer_details_and_localized():
    languages = rows("registry_languages")
    assert {r["language_code"] for r in languages} == {"en", "am", "om", "ti"}
    for row in languages:
        code = row["language_code"]
        label = json.loads(row["domain_translation"])["cropsown_record_tab"]
        assert label and "_" not in label, code
        if code == "en":
            assert label == "Farmer details"
        else:
            assert label.lower() != "farmer details", (code, label)
