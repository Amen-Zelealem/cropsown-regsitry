"""Registry list filters and ID column (g2p_register_schemas.filter_schema).

The season filter offers the Master Data CROP_SEASON codes the records hold; the Crop Sown and
Farmers lists filter by status and location; every filter names a real column; the ID column
header no longer says "Crop sown ID" on lists that are not Crop Sown records."""
import json
import re
from pathlib import Path
from seed_rows import rows

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "src/openg2p_registry_cropsown_extension"
SEASONS = ROOT / "tests/fixtures/pack/packs/ETH-OAN/domains/agriculture/crop_season.json"
REGIONS = {"ET01", "ET02", "ET03", "ET04", "ET05", "ET06", "ET07", "ET08", "ET11", "ET12", "ET13", "ET14",
           "ET15", "ET16"}  # level 1 of the ETH-OAN geography in Master Data


def schemas():
    mnemonics = {r["register_id"]: r["register_mnemonic"] for r in rows("g2p_register_definitions")}
    return {mnemonics[r["register_id"]]: json.loads(r["filter_schema"]) for r in rows("g2p_register_schemas")
            if mnemonics[r["register_id"]] in ("CropSown", "Farmer")}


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
    assert not any(o["value"].startswith("CROP_SEASON_") for o in season["options_source"])


def test_the_crop_year_filter_shows_ethiopian_years_for_gregorian_values():
    year = next(e for e in schemas()["CropSown"] if e["field_name"] == "crop_year")
    assert year["filter_type"] == "dropdown"
    assert {o["value"]: o["label"] for o in year["options_source"]} == {
        "2026": "2019 Ethiopian calendar (2026)",
        "2027": "2020 Ethiopian calendar (2027)",
    }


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



def test_the_id_column_header_is_neutral_in_every_language():
    for row in rows("registry_languages"):
        assert json.loads(row["core_translation"])["id"] == "ID", row["language_code"]
