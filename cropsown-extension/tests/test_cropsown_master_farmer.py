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
from seed_rows import rows

PACKAGE = "openg2p_registry_cropsown_extension"
if os.environ.get("REGISTRY_EXTENSION_MODULE", PACKAGE) != PACKAGE:
    pytest.skip("Crop Sown register ids", allow_module_level=True)

META = Path(__file__).resolve().parents[1] / "src" / PACKAGE / "meta_data"
FARMER = "fa120001-0000-4000-8000-000000000001"
CROPSOWN = "6b06a95a-9a6c-5a33-a33d-c1625716c59c"


def _sql(path: Path) -> str:
    return re.sub(r"^\s*--.*$", "", path.read_text(encoding="utf-8"), flags=re.M)


def test_farmer_is_the_master_of_crop_sown():
    definitions = {r["register_id"]: r for r in rows("g2p_register_definitions")}
    assert definitions[CROPSOWN]["master_register_id"] == FARMER
    assert definitions[FARMER]["register_mnemonic"] == "Farmer"
