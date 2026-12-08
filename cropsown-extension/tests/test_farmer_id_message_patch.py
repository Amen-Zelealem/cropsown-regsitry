"""Databases seeded before Farmer IDs became 10 digits get the corrected English message."""
import re
from pathlib import Path

PACKAGE = "openg2p_registry_cropsown_extension"
META = Path(__file__).resolve().parents[1] / "src" / PACKAGE / "meta_data"
OLD = "followed by exactly 12 digits, preserving leading zeroes."
NEW = "followed by exactly 10 or 12 digits, preserving leading zeroes."


def _sql() -> str:
    path = META / "zz-oan" / "97z_farmer_id_message.sql"
    return " ".join(re.sub(r"^\s*--.*$", "", path.read_text(encoding="utf-8"), flags=re.M).split())


def test_only_the_exact_old_english_wording_is_replaced():
    sql = _sql()
    assert f"'{OLD}'" in sql and f"'{NEW}'" in sql
    assert "language_code = 'en'" in sql
    assert f"LIKE '%{OLD}%'" in sql


def test_the_new_wording_matches_the_seeded_message():
    seeds = " ".join(p.read_text(encoding="utf-8") for p in (META / "zz-oan").glob("*.sql") if p.name != "97z_farmer_id_message.sql")
    seeds += (META / "zzzzzz_field_translations.sql").read_text(encoding="utf-8")
    assert NEW in seeds
