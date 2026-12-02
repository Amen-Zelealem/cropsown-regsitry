"""A record whose link and Farmer ID disagree is never refreshed, and says so.

Synthetic data only. The link is farmer_uuid; farmer_id on the record is a checked echo."""
import datetime
import importlib
import os
import unittest

from sqlalchemy import Boolean, Date, String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
projection = importlib.import_module(PACKAGE + ".farmer_reference.projection")
messages = importlib.import_module(PACKAGE + ".farmer_reference.messages")

FARMER_ID, OTHER_FARMER_ID = "FR-000000000001", "FR-000000000002"
FAN, OTHER_FAN = "1000000000000001", "1000000000000002"
LINKED = "Farmer reference linked"


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    __tablename__ = "farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_id: Mapped[str] = mapped_column(String)
    fayda_fan_id: Mapped[str] = mapped_column(String)
    record_status: Mapped[str] = mapped_column(String)
    first_name: Mapped[str] = mapped_column(String, nullable=True)
    middle_name: Mapped[str] = mapped_column(String, nullable=True)
    last_name: Mapped[str] = mapped_column(String, nullable=True)
    gender: Mapped[str] = mapped_column(String, nullable=True)
    date_of_birth: Mapped[datetime.date] = mapped_column(Date, nullable=True)
    mobile_number: Mapped[str] = mapped_column(String, nullable=True)
    marital_status: Mapped[str] = mapped_column(String, nullable=True)
    education_level: Mapped[str] = mapped_column(String, nullable=True)
    language_spoken: Mapped[str] = mapped_column(String, nullable=True)
    disabled: Mapped[bool] = mapped_column(Boolean, nullable=True)
    disability_type: Mapped[str] = mapped_column(String, nullable=True)


class Record(Base):
    __tablename__ = "records"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_uuid: Mapped[str] = mapped_column(String, nullable=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    fayda_fan_id: Mapped[str] = mapped_column(String, nullable=True)
    link_foundational_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_name: Mapped[str] = mapped_column(String, nullable=True)
    farmer_reference_status: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)
    search_text: Mapped[str] = mapped_column(String, nullable=True)
    record_name: Mapped[str] = mapped_column(String, nullable=True)
    farmer_gender: Mapped[str] = mapped_column(String, nullable=True)
    farmer_date_of_birth: Mapped[datetime.date] = mapped_column(Date, nullable=True)
    farmer_mobile_number: Mapped[str] = mapped_column(String, nullable=True)
    farmer_marital_status: Mapped[str] = mapped_column(String, nullable=True)
    farmer_education_level: Mapped[str] = mapped_column(String, nullable=True)
    farmer_language_spoken: Mapped[str] = mapped_column(String, nullable=True)
    farmer_disabled: Mapped[bool] = mapped_column(Boolean, nullable=True)
    farmer_disability_type: Mapped[str] = mapped_column(String, nullable=True)

    def get_search_text_fields(self):
        return self.farmer_name

    def get_record_name_fields(self):
        return self.farmer_name


class LinkMismatch(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        async with self.sessions.begin() as session:
            session.add_all([
                Farmer(internal_record_id="f1", farmer_id=FARMER_ID, fayda_fan_id=FAN, record_status="ACTIVE",
                       first_name="Abebe", last_name="Kebede", gender="MALE", mobile_number="+251911000001"),
                Farmer(internal_record_id="f2", farmer_id=OTHER_FARMER_ID, fayda_fan_id=OTHER_FAN,
                       record_status="ACTIVE", first_name="Sara", last_name="Alemu", gender="FEMALE"),
                Record(internal_record_id="good", farmer_uuid="f1", farmer_id=FARMER_ID, record_status="ACTIVE",
                       farmer_name="Old", farmer_reference_status=LINKED),
                # Linked to f2 but carries f1's Farmer ID.
                Record(internal_record_id="wrong-id", farmer_uuid="f2", farmer_id=FARMER_ID,
                       record_status="ACTIVE", farmer_name="Typed", farmer_reference_status=LINKED,
                       farmer_gender="MALE"),
            ])

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def row(self, key):
        async with self.sessions() as session:
            return await session.get(Record, key)

    async def refresh(self, farmer_key):
        async with self.sessions.begin() as session:
            farmer = await session.get(Farmer, farmer_key)
            return await projection.refresh_linked_records(session, farmer, Record)

    async def test_a_mismatched_record_is_flagged_and_receives_nothing(self):
        with self.assertLogs("oan-farmer-reference-projection", "WARNING"):
            self.assertEqual(await self.refresh("f2"), 0)
        row = await self.row("wrong-id")
        self.assertEqual(row.farmer_reference_status, messages.FARMER_REFERENCE_LINK_MISMATCH)
        self.assertEqual((row.farmer_id, row.farmer_uuid, row.farmer_name, row.farmer_gender),
                         (FARMER_ID, "f2", "Typed", "MALE"))

    async def test_a_matching_record_is_still_refreshed_and_stays_linked(self):
        self.assertEqual(await self.refresh("f1"), 1)
        row = await self.row("good")
        self.assertEqual((row.farmer_name, row.farmer_gender), ("Abebe Kebede", "MALE"))
        self.assertEqual(row.farmer_reference_status, LINKED)

    async def test_the_flag_clears_when_the_ids_agree_again(self):
        with self.assertLogs("oan-farmer-reference-projection", "WARNING"):
            await self.refresh("f2")
        async with self.sessions.begin() as session:
            (await session.get(Record, "wrong-id")).farmer_id = OTHER_FARMER_ID
        self.assertEqual(await self.refresh("f2"), 1)
        row = await self.row("wrong-id")
        self.assertEqual(row.farmer_reference_status, LINKED)
        self.assertEqual(row.farmer_gender, "FEMALE")

    async def test_another_farmers_refresh_does_not_flag_a_correct_record(self):
        with self.assertLogs("oan-farmer-reference-projection", "WARNING"):
            await self.refresh("f2")
        self.assertEqual((await self.row("good")).farmer_reference_status, LINKED)

    async def test_the_activation_path_still_raises_on_a_mismatch(self):
        async with self.sessions.begin() as session:
            farmer = await session.get(Farmer, "f2")
            row = await session.get(Record, "wrong-id")
            with self.assertRaises(projection.FarmerReferenceError):
                projection._mirror(row, farmer)
        self.assertEqual((await self.row("wrong-id")).farmer_gender, "MALE")


if __name__ == "__main__":
    unittest.main()
