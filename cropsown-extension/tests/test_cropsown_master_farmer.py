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

projection = importlib.import_module(PACKAGE + ".farmer_reference.projection")
Error = importlib.import_module(PACKAGE + ".farmer_reference.profile").FarmerReferenceError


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


def test_overlay_copies_farmer_uuid_into_the_link_of_existing_records():
    overlay = META / "zz-oan" / "97t_cropsown_master_farmer.sql"
    sql = " ".join(_sql(overlay).split())
    assert 'UPDATE "public"."g2p_register_crop_sowns" c SET link_internal_record_id = c.farmer_uuid' in sql
    assert "f.internal_record_id = c.farmer_uuid" in sql
    assert "history" not in sql and "g2p_intake_form_crop_sowns" not in sql


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    __tablename__ = "farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_id: Mapped[str] = mapped_column(String)
    fayda_fan_id: Mapped[str] = mapped_column(String)
    record_status: Mapped[str] = mapped_column(String)
    last_approved_at: Mapped[str] = mapped_column(String, nullable=True)
    last_approved_by: Mapped[str] = mapped_column(String, nullable=True)
    first_name: Mapped[str] = mapped_column(String, nullable=True)
    middle_name: Mapped[str] = mapped_column(String, nullable=True)
    last_name: Mapped[str] = mapped_column(String, nullable=True)


class Holding(Base):
    """The live Crop Sown row: farmer_uuid plus the platform's parent link."""
    __tablename__ = "holdings"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    link_internal_record_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_uuid: Mapped[str] = mapped_column(String, nullable=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    fayda_fan_id: Mapped[str] = mapped_column(String, nullable=True)
    link_foundational_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_name: Mapped[str] = mapped_column(String, nullable=True)
    search_text: Mapped[str] = mapped_column(String, nullable=True)
    record_name: Mapped[str] = mapped_column(String, nullable=True)

    def get_search_text_fields(self):
        return f"{self.farmer_name} {self.farmer_id}"

    def get_record_name_fields(self):
        return self.farmer_name


class LinkProjectionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        async with self.sessions.begin() as session:
            session.add_all([
                Farmer(internal_record_id="farmer-1", farmer_id="FR-0000000001",
                       fayda_fan_id="0000000000000001", record_status="ACTIVE",
                       last_approved_at="2026-12-01", last_approved_by="reviewer",
                       first_name="Abebe", last_name="Kebede"),
                Holding(internal_record_id="holding-1", farmer_uuid="farmer-1",
                        farmer_id="FR-0000000001"),
                Holding(internal_record_id="holding-2", farmer_uuid="farmer-2",
                        farmer_id="FR-0000000001"),
            ])

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def test_approved_farmer_becomes_the_parent_link(self):
        async with self.sessions.begin() as session:
            row = await session.get(Holding, "holding-1")
            self.assertEqual(await projection.refresh_domain_on_ingest(session, Farmer, row), 1)
            self.assertEqual(row.link_internal_record_id, "farmer-1")
            self.assertEqual(row.link_internal_record_id, row.farmer_uuid)
            # Nothing left to change on a second pass.
            self.assertEqual(await projection.refresh_domain_on_ingest(session, Farmer, row), 0)

    async def test_a_lost_link_is_restored(self):
        async with self.sessions.begin() as session:
            row = await session.get(Holding, "holding-1")
            await projection.refresh_domain_on_ingest(session, Farmer, row)
            row.link_internal_record_id = None
            self.assertEqual(await projection.refresh_domain_on_ingest(session, Farmer, row), 1)
            self.assertEqual(row.link_internal_record_id, "farmer-1")

    async def test_no_link_without_an_approved_farmer(self):
        with self.assertRaisesRegex(Error, "DEPENDENCY_REQUIRED"):
            async with self.sessions.begin() as session:
                await projection.refresh_domain_on_ingest(session, Farmer, await session.get(Holding, "holding-2"))
        async with self.sessions() as session:
            self.assertIsNone((await session.get(Holding, "holding-2")).link_internal_record_id)
