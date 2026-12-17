"""Crop Sown register list: a "Fayda FIN ID" column right after "Fayda FAN ID", so a row shows
its FAN in one column and its FIN in the other."""
import json

from seed_rows import rows


def test_the_fin_column_follows_the_fan_column_of_the_crop_sown_list():
    (register,) = [r["register_id"] for r in rows("g2p_register_definitions") if r["register_mnemonic"] == "CropSown"]
    (schema,) = [r for r in rows("g2p_register_schemas") if r["register_id"] == register]
    columns = sorted(json.loads(schema["search_result_schema"]), key=lambda c: c["order"])
    names = [c["field_name"] for c in columns]
    assert names[names.index("fayda_fan_id") + 1] == "fayda_fin" and names.count("fayda_fin") == 1
    assert columns[names.index("fayda_fin")]["display_label"] == "Fayda FIN ID"


def test_every_language_has_a_header_for_the_column():
    for row in rows("registry_languages"):
        assert json.loads(row["domain_translation"]).get("fayda_fin"), row["language_code"]
