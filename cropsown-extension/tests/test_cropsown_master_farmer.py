"""The Farmer register is the master register of Crop Sown, linked through link_internal_record_id."""
import importlib
import os
import re
import unittest
from pathlib import Path

import pytest
from sqlalchemy import String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PACKAGE = "openg2p_registry_cropsown_extension"
if os.environ.get("REGISTRY_EXTENSION_MODULE", PACKAGE) != PACKAGE:
    pytest.skip("Crop Sown register ids", allow_module_level=True)

META = Path(__file__).resolve().parents[1] / "src" / PACKAGE / "meta_data"
FARMER = "fa120001-0000-4000-8000-000000000001"
CROPSOWN = "6b06a95a-9a6c-5a33-a33d-c1625716c59c"



def _sql(path: Path) -> str:
    return re.sub(r"^\s*--.*$", "", path.read_text(encoding="utf-8"), flags=re.M)


def test_overlay_makes_farmer_the_master_of_crop_sown():
    overlay = META / "zz-oan" / "97t_cropsown_master_farmer.sql"
    sql = " ".join(_sql(overlay).split())
    assert f"""SET "master_register_id" = '{FARMER}'""" in sql
    assert f"""WHERE "register_id" = '{CROPSOWN}'""" in sql
    # The Farmer register row is created by zz_farmer_register.sql; the overlay waits for it.
    assert f"""WHERE "register_id" = '{FARMER}' AND "register_mnemonic" = 'Farmer'""" in sql
    # Nothing later puts Crop Sown back at the top level.
    for path in sorted((META / "zz-oan").glob("*.sql")):
        if path.name > overlay.name:
            assert "master_register_id" not in _sql(path), path.name


def test_overlay_links_existing_records_to_their_one_active_farmer_by_farmer_id():
    overlay = META / "zz-oan" / "97t_cropsown_master_farmer.sql"
    sql = " ".join(_sql(overlay).split())
    assert 'UPDATE "public"."g2p_register_crop_sowns" c SET link_internal_record_id = f.internal_record_id' in sql
    assert "f.functional_record_id = c.farmer_id" in sql and "f.record_status = 'ACTIVE'" in sql
    assert "= 1" in sql and "farmer_uuid" not in sql
    assert "history" not in sql and "g2p_intake_form_crop_sowns" not in sql
