"""Registry list filters and ID column (zz-oan/97u_registry_list_filters.sql).

The season filter offers the Master Data CROP_SEASON codes the records hold; the Crop Sown and
Farmers lists filter by status and location; every filter names a real column; the ID column
header no longer says "Crop sown ID" on lists that are not Crop Sown records."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "src/openg2p_registry_cropsown_extension"
ZZ_OAN = PKG / "meta_data/zz-oan"
OVERLAY = ZZ_OAN / "97u_registry_list_filters.sql"
SEASONS = ROOT / "tests/fixtures/pack/packs/ETH-OAN/domains/agriculture/crop_season.json"
REGIONS = {"ET01", "ET02", "ET03", "ET04", "ET05", "ET06", "ET07", "ET08", "ET11", "ET12", "ET13", "ET14",
           "ET15", "ET16"}  # level 1 of the ETH-OAN geography in Master Data


def schemas():
    sql = OVERLAY.read_text(encoding="utf-8")
    found = {}
    for body, mnemonic in re.findall(
            r"SET \"filter_schema\" = '(\[.*?\])'::json\s+WHERE \"register_id\" = \(SELECT \"register_id\" FROM "
            r"\"public\".\"g2p_register_definitions\" WHERE \"register_mnemonic\" = '(\w+)'\);", sql, re.S):
        found[mnemonic] = json.loads(body)
    return found


def model_columns(path):
    return set(re.findall(r"^\s+(\w+): Mapped\[", path.read_text(encoding="utf-8"), re.M)) | {"record_status"}


def test_both_lists_get_a_whole_filter_schema():
    found = schemas()
    assert set(found) == {"CropSown", "Farmer"}
    for mnemonic, entries in found.items():
        assert len(entries) <= 10, mnemonic  # the platform refuses more than 10 filter fields
        assert [e["order"] for e in entries] == list(range(1, len(entries) + 1)), mnemonic
        for entry in entries:
            assert entry["filter_type"] in {"text", "dropdown"}, entry
            if entry["filter_type"] == "dropdown":
                assert entry["options_source"], entry


def test_the_season_filter_offers_the_codes_the_records_hold():
    pack = {v["value_code"]: v["value_display"] for v in json.loads(SEASONS.read_text(encoding="utf-8"))["values"]}
    season = next(e for e in schemas()["CropSown"] if e["field_name"] == "production_season")
    assert {o["value"]: o["label"] for o in season["options_source"]} == pack
    assert "CROP_SEASON_" not in OVERLAY.read_text(encoding="utf-8").split("UPDATE", 1)[1]


def test_status_and_location_filters_on_real_columns():
    columns = {"CropSown": model_columns(PKG / "register_domain/models/crop_sown.py"),
               "Farmer": model_columns(PKG / "register_domain/models/farmer.py")}
    for mnemonic, entries in schemas().items():
        names = {e["field_name"] for e in entries}
        assert names <= columns[mnemonic], names - columns[mnemonic]
        assert {"record_status", "zone_name", "woreda_name", "kebele_name"} <= names
        status = next(e for e in entries if e["field_name"] == "record_status")
        assert {o["value"] for o in status["options_source"]} == {"ACTIVE", "INACTIVE"}
        region = next(e for e in entries if e["display_label"] == "Region")
        assert region["field_name"] == {"CropSown": "region", "Farmer": "region_id"}[mnemonic]
        assert {o["value"] for o in region["options_source"]} == REGIONS


def test_the_id_column_header_is_neutral_in_every_language_and_last_word():
    sql = OVERLAY.read_text(encoding="utf-8")
    update = sql.split('UPDATE "public"."registry_languages"')[1].split(";")[0]
    assert "'{\"id\": \"ID\"}'" in update and "WHERE" not in update
    names = sorted(p.name for p in ZZ_OAN.glob("*.sql"))
    assert names.index("30_label_casing.sql") < names.index(OVERLAY.name)  # 30 set "Crop sown ID"
    later = names[names.index(OVERLAY.name) + 1:]
    for name in later:
        assert '"id":' not in (ZZ_OAN / name).read_text(encoding="utf-8"), name
    assert '"id":' not in (PKG / "meta_data/zzzzzz_field_translations.sql").read_text(encoding="utf-8")
