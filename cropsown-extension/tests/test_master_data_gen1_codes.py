"""Master Data codes follow the Gen1 codes of the ETH-OAN pack (openg2p-data PR #94): what Crop Sown
offers and writes is the new code, and 97s_master_data_gen1_codes.sql moves what it already holds."""

import csv
import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_cropsown_extension"
REPO = pathlib.Path(__file__).resolve().parents[2]
ZZ_OAN = ROOT / "meta_data" / "zz-oan"
OVERLAY = ZZ_OAN / "97s_master_data_gen1_codes.sql"


def renamed():
    """list -> {old: new} from the overlay's codelist_renamed rows."""
    sql = OVERLAY.read_text(encoding="utf-8")
    block = sql.split("INSERT INTO codelist_renamed")[1].split("ON CONFLICT")[0]
    out = {}
    for list_id, old, new in re.findall(r"\('([A-Z_]+)', '((?:[^']|'')*)', '((?:[^']|'')*)'\)", block):
        out.setdefault(list_id, {})[old.replace("''", "'")] = new.replace("''", "'")
    return out


def test_the_overlay_moves_every_coded_column_and_keeps_the_dates_last():
    sql = OVERLAY.read_text(encoding="utf-8")
    for column, register in (("commodity", "cultivations"), ("disease_type", "infestations"),
                             ("ownership_type", "plannings"), ("water_source", "clusters"),
                             ("gender", "farmers"), ("farmer_gender", "crop_sowns")):
        assert f"('{column}', " in sql and f", '{register}')" in sql
    assert renamed()["CROP_COMMODITY"]["CROP_TEFF"] == "teff"
    assert renamed()["GENDER"] == {"MALE": "Male", "FEMALE": "Female"}
    names = sorted(p.name for p in ZZ_OAN.glob("*.sql"))
    assert names[-1] == "98_ethiopian_dates.sql" and len({n.split("_")[0] for n in names}) == len(names)


def test_the_odk_crop_list_offers_no_code_the_overlay_replaces():
    with open(REPO / "odk" / "media" / "mds" / "crop_name.csv", encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))[1:]
    crops, categories = {r[0] for r in rows}, {r[2] for r in rows}
    assert crops and not crops & set(renamed()["CROP_COMMODITY"])
    assert not categories & set(renamed()["CROP_CATEGORY"])
    # One value per crop: Barley, Noug and Korarima took the Gen1 code and name.
    assert {"food_barley", "nug", "korerima"} <= crops and "oil_seeds" in categories


def test_gender_is_the_gender_code_everywhere_crop_sown_sets_it():
    for path in (ROOT / "meta_data" / "register-metadata" / "zz_farmer_register.sql",
                 ZZ_OAN / "40_farmer_tab_layout.sql", ZZ_OAN / "97m_record_farmer_profile.sql"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r'"value": ?"(MALE|FEMALE)"', text), path.name
        assert re.search(r'"value": ?"Male"', text) and re.search(r'"value": ?"Female"', text), path.name
    spec = importlib.util.spec_from_file_location("claims", ROOT / "register_domain" / "identity_claims.py")
    claims = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(claims)
    assert set(claims.CLAIM_MAPPING["gender"]["values"].values()) == {"Male", "Female"}


# --- The ODK transform stores the code the form sends: a pack code is never rewritten ------------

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
    old = renamed()
    for code, new in old["CROP_COMMODITY"].items():
        if code.startswith("CROP_COMMODITY_"):
            assert _planned(template, code)[0] == new and new in crops, code
    for code, new in old["CROP_CATEGORY"].items():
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

    for old, new in renamed()["CROP_DISEASE"].items():
        assert disease(new) == new and disease(old) == new
    assert disease("alternaria_leaf_blight") == "alternaria_leaf_blight"
