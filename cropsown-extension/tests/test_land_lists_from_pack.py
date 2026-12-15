"""Ownership type, Land preparation method and Cultivation type read the ETH-OAN pack's
LAND_OWNERSHIP_TYPE, LAND_PREPARATION_METHOD and FARM_MACHINERY lists, on the web form
and in the ODK forms (build_mds_forms.py)."""
import importlib.util
import json
from pathlib import Path
from seed_rows import sections, widgets

REPO = Path(__file__).resolve().parents[2]
NEW_LISTS = {"OWNERSHIP_TYPE": "LAND_OWNERSHIP_TYPE", "LAND_PREP_METHOD": "LAND_PREPARATION_METHOD",
             "MACHINERY": "FARM_MACHINERY"}


def test_the_seeded_dropdowns_read_the_new_lists():
    read = {(w.get("widget-data-source") or {}).get("params", {}).get("attribute_id")
            for schema in sections().values() for w in widgets(schema)}
    assert not read & set(NEW_LISTS), read & set(NEW_LISTS)
    assert set(NEW_LISTS.values()) <= read


def _builder():
    spec = importlib.util.spec_from_file_location("build_mds_forms", REPO / "odk/tools/build_mds_forms.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_odk_forms_read_the_new_lists():
    lists = _builder().INLINE_LISTS
    assert (lists["ownership"], lists["land_prep_method"], lists["cult_method"]) == (
        "LAND_OWNERSHIP_TYPE", "LAND_PREPARATION_METHOD", "FARM_MACHINERY")
    manifest = json.loads((REPO / "odk/forms/manifest.json").read_text(encoding="utf-8"))
    used = {name for form in manifest["forms"] for name in form["master_data_lists"].values()}
    assert not used & set(NEW_LISTS), used & set(NEW_LISTS)
    assert set(NEW_LISTS.values()) <= used
