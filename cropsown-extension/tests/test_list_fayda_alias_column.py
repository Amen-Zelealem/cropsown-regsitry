"""Crop Sown register list: show the Fayda Alias Number only; the FIN must not appear in search results."""
import json

from seed_rows import rows


def test_the_crop_sown_list_shows_fan_and_excludes_fin():
    (register,) = [r["register_id"] for r in rows("g2p_register_definitions") if r["register_mnemonic"] == "CropSown"]
    (schema,) = [r for r in rows("g2p_register_schemas") if r["register_id"] == register]
    columns = sorted(json.loads(schema["search_result_schema"]), key=lambda c: c["order"])
    assert [c["order"] for c in columns] == list(range(1, len(columns) + 1))
    names = [c["field_name"] for c in columns]
    assert "fayda_fan_id" in names
    assert "fayda_fin" not in names
    assert columns[names.index("fayda_fan_id")]["display_label"] == "Fayda Alias Number (FAN)"


def test_every_language_has_a_header_for_the_fan_column():
    for row in rows("registry_languages"):
        assert json.loads(row["domain_translation"]).get("fayda_fan_id"), row["language_code"]
