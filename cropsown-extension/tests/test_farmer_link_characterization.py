"""Characterization of how a Crop record is linked to its Farmer, and where it diverges.

These tests pin down what the code does today so a later change that moves the
farmer attributes to a read-through (or removes the copies) is a visible,
deliberate edit. They assert current behaviour, including behaviour that looks
odd (marked CURRENT QUIRK); none of them says the behaviour is right.

Scope: the link (``farmer_uuid``), the copied farmer attributes, and the
``farmer_name`` compatibility display/search cache. Identifier format rules are
NOT tested here (they are covered in test_farmer_reference_contract.py and are
the subject of separate ID work). The fixtures below are the existing valid
12-digit Farmer IDs and 16-digit FANs used across this suite.
"""
import datetime
import importlib
import os
import re
import unittest
from pathlib import Path

from sqlalchemy import Boolean, Date, String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
projection = importlib.import_module(PACKAGE + ".farmer_reference.projection")
SOURCE = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension"

# Fixtures live here only, so an ID-format change touches one place.
FARMER_ID, FAN = "FR-000000000001", "0000000000000001"
OTHER_FARMER_ID, OTHER_FAN = "FR-000000000002", "0000000000000002"


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    """The local Farmer reference (a cache of the master Farmer Registry)."""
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
    disabled: Mapped[bool] = mapped_column(Boolean, nullable=True)
    marital_status: Mapped[str] = mapped_column(String, nullable=True)
    education_level: Mapped[str] = mapped_column(String, nullable=True)
    language_spoken: Mapped[str] = mapped_column(String, nullable=True)
    disability_type: Mapped[str] = mapped_column(String, nullable=True)


class Record(Base):
    """A Crop record: the farmer_* columns are copies, farmer_name a compatibility cache."""
    __tablename__ = "records"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_uuid: Mapped[str] = mapped_column(String, nullable=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    fayda_fan_id: Mapped[str] = mapped_column(String, nullable=True)
    link_foundational_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_name: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)
    search_text: Mapped[str] = mapped_column(String, nullable=True)
    record_name: Mapped[str] = mapped_column(String, nullable=True)
    farmer_gender: Mapped[str] = mapped_column(String, nullable=True)
    farmer_date_of_birth: Mapped[datetime.date] = mapped_column(Date, nullable=True)
    farmer_mobile_number: Mapped[str] = mapped_column(String, nullable=True)
    farmer_disabled: Mapped[bool] = mapped_column(Boolean, nullable=True)
    farmer_marital_status: Mapped[str] = mapped_column(String, nullable=True)
    farmer_education_level: Mapped[str] = mapped_column(String, nullable=True)
    farmer_language_spoken: Mapped[str] = mapped_column(String, nullable=True)
    farmer_disability_type: Mapped[str] = mapped_column(String, nullable=True)
    business_data: Mapped[str] = mapped_column(String, default="season-2026;land-A")

    def get_search_text_fields(self):
        return f"{self.farmer_name} {self.farmer_id} {self.business_data}"

    def get_record_name_fields(self):
        return self.farmer_name


class LinkageBase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        async with self.sessions.begin() as session:
            session.add_all([
                Farmer(internal_record_id="local-1", farmer_id=FARMER_ID, fayda_fan_id=FAN, record_status="ACTIVE",
                       first_name="Abebe", middle_name="Bekele", last_name="Kebede", gender="MALE",
                       date_of_birth=datetime.date(1980, 5, 1), mobile_number="+251911000001", disabled=False),
                Farmer(internal_record_id="local-2", farmer_id=OTHER_FARMER_ID, fayda_fan_id=OTHER_FAN,
                       record_status="ACTIVE", first_name="Sara", last_name="Alemu", gender="FEMALE"),
                # Linked by farmer_uuid, copies already present.
                Record(internal_record_id="linked", farmer_uuid="local-1", farmer_id=FARMER_ID, fayda_fan_id=FAN,
                       farmer_name="Abebe Bekele Kebede", record_status="ACTIVE", farmer_gender="MALE",
                       farmer_mobile_number="+251911000001"),
                # Carries Farmer 1's identifiers but no link.
                Record(internal_record_id="pair-only", farmer_uuid=None, farmer_id=FARMER_ID, fayda_fan_id=FAN,
                       farmer_name="Typed Name", record_status="ACTIVE"),
                # Linked to Farmer 2 while carrying Farmer 1's identifiers.
                Record(internal_record_id="other-link", farmer_uuid="local-2", farmer_id=FARMER_ID, fayda_fan_id=FAN,
                       farmer_name="Typed Name", record_status="ACTIVE"),
            ])

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def row(self, model, key):
        async with self.sessions() as session:
            return await session.get(model, key)

    async def refresh(self, farmer_key="local-1"):
        async with self.sessions.begin() as session:
            farmer = await session.get(Farmer, farmer_key)
            return await projection.refresh_linked_records(session, farmer, Record)

    async def edit_farmer(self, **values):
        async with self.sessions.begin() as session:
            farmer = await session.get(Farmer, "local-1")
            for key, value in values.items():
                setattr(farmer, key, value)


class LinkByFarmerUuid(LinkageBase):
    async def test_refresh_follows_farmer_uuid_not_the_identifier_pair(self):
        await self.edit_farmer(gender="OTHER")
        self.assertEqual(await self.refresh(), 1)
        self.assertEqual((await self.row(Record, "linked")).farmer_gender, "OTHER")
        # Same identifiers but no link: never selected, never linked.
        pair_only = await self.row(Record, "pair-only")
        self.assertIsNone(pair_only.farmer_uuid)
        self.assertIsNone(pair_only.farmer_gender)
        self.assertEqual(pair_only.farmer_name, "Typed Name")
        # Linked to another Farmer: a refresh of Farmer 1 leaves it alone.
        self.assertIsNone((await self.row(Record, "other-link")).farmer_gender)

    async def test_refresh_copies_identity_and_fan_into_link_foundational_id(self):
        await self.refresh()
        linked = await self.row(Record, "linked")
        self.assertEqual((linked.farmer_id, linked.fayda_fan_id, linked.link_foundational_id),
                         (FARMER_ID, FAN, FAN))


class MirrorDivergence(LinkageBase):
    """The copies on the record can differ from the linked Farmer."""

    async def test_a_farmer_change_is_not_visible_on_the_record_until_a_refresh(self):
        await self.edit_farmer(gender="OTHER", mobile_number="+251911000099")
        linked, farmer = await self.row(Record, "linked"), await self.row(Farmer, "local-1")
        self.assertNotEqual(linked.farmer_gender, farmer.gender)
        self.assertNotEqual(linked.farmer_mobile_number, farmer.mobile_number)
        await self.refresh()
        linked = await self.row(Record, "linked")
        self.assertEqual((linked.farmer_gender, linked.farmer_mobile_number), ("OTHER", "+251911000099"))

    async def test_a_value_the_farmer_loses_stays_on_the_record(self):
        # CURRENT QUIRK: the record is "never cleared", so it keeps a value the
        # linked Farmer no longer has. The two now disagree, and nothing heals it.
        await self.edit_farmer(gender=None, mobile_number="")
        await self.refresh()
        linked, farmer = await self.row(Record, "linked"), await self.row(Farmer, "local-1")
        self.assertIsNone(farmer.gender)
        self.assertEqual(linked.farmer_gender, "MALE")
        self.assertEqual(linked.farmer_mobile_number, "+251911000001")
        self.assertEqual(await projection.fill_empty_profiles(self.engine, "farmers", "records"), 0)
        self.assertEqual((await self.row(Record, "linked")).farmer_gender, "MALE")

    async def test_the_deploy_fill_does_not_overwrite_a_value_that_differs_from_the_farmer(self):
        await self.edit_farmer(gender="FEMALE")
        await projection.fill_empty_profiles(self.engine, "farmers", "records")
        self.assertEqual((await self.row(Record, "linked")).farmer_gender, "MALE")
        # ...but it does fill an empty copy, from the Farmer.
        self.assertEqual((await self.row(Record, "linked")).farmer_date_of_birth, datetime.date(1980, 5, 1))

    async def test_the_deploy_fill_skips_a_record_whose_farmer_id_is_not_its_farmers(self):
        await projection.fill_empty_profiles(self.engine, "farmers", "records")
        # "other-link" is linked to Farmer 2 but carries Farmer 1's ID: left empty.
        self.assertIsNone((await self.row(Record, "other-link")).farmer_gender)

    async def test_a_record_linked_to_a_farmer_of_another_id_is_not_refreshed(self):
        await self.edit_farmer(gender="OTHER")
        async with self.sessions.begin() as session:
            farmer = await session.get(Farmer, "local-2")
            with self.assertLogs("oan-farmer-reference-projection", "WARNING"):
                self.assertEqual(await projection.refresh_linked_records(session, farmer, Record), 0)
        other = await self.row(Record, "other-link")
        self.assertEqual((other.farmer_id, other.farmer_gender), (FARMER_ID, None))


class FarmerNameCompatibilityCache(LinkageBase):
    """farmer_name is a display/search cache kept for compatibility, not a farmer attribute."""

    async def test_it_is_the_linked_farmers_name_parts_joined(self):
        await self.edit_farmer(first_name="Abe", middle_name=None, last_name="  Tadesse ")
        await self.refresh()
        linked = await self.row(Record, "linked")
        self.assertEqual(linked.farmer_name, "Abe Tadesse")

    async def test_it_feeds_the_record_name_and_search_text(self):
        await self.edit_farmer(last_name="Tadesse")
        await self.refresh()
        linked = await self.row(Record, "linked")
        self.assertEqual(linked.record_name, "Abebe Bekele Tadesse")
        self.assertEqual(linked.search_text, f"Abebe Bekele Tadesse {FARMER_ID} season-2026;land-A")

    async def test_it_is_stale_after_a_farmer_rename_until_a_refresh(self):
        await self.edit_farmer(last_name="Tadesse")
        self.assertEqual((await self.row(Record, "linked")).farmer_name, "Abebe Bekele Kebede")

    async def test_it_is_overwritten_even_when_the_farmer_has_no_name(self):
        # CURRENT QUIRK: unlike the farmer_* copies, the name is not protected
        # by "never cleared"; a Farmer without name parts blanks it.
        await self.edit_farmer(first_name=None, middle_name=None, last_name=None)
        await self.refresh()
        self.assertIsNone((await self.row(Record, "linked")).farmer_name)

    async def test_an_unlinked_record_keeps_whatever_name_was_typed(self):
        await self.refresh()
        self.assertEqual((await self.row(Record, "pair-only")).farmer_name, "Typed Name")


class RefreshWritesOnlyTheCopies(LinkageBase):
    async def test_business_data_is_untouched(self):
        await self.edit_farmer(gender="OTHER", last_name="Tadesse")
        await self.refresh()
        self.assertEqual((await self.row(Record, "linked")).business_data, "season-2026;land-A")


class SourceContract(unittest.TestCase):
    """Static facts about which columns are links, copies and the compatibility cache."""

    def declared(self, name):
        text = (SOURCE / name).read_text(encoding="utf-8")
        return set(re.findall(r"^    (\w+): (?:Mapped|Optional)\b", text, re.M))

    def test_the_crop_record_holds_the_link_and_every_copy_target(self):
        crop = self.declared("register_domain/models/crop_sown.py")
        self.assertIn("farmer_uuid", crop)
        self.assertIn("farmer_name", crop)
        self.assertTrue(set(projection.MIRRORED_PROFILE_FIELDS.values()) <= crop)

    def test_every_copied_value_has_a_source_column_on_the_local_farmer(self):
        farmer = self.declared("register_domain/models/farmer.py")
        schema = self.declared("register_domain/schemas/farmer.py")
        sources = set(projection.MIRRORED_PROFILE_FIELDS)
        self.assertTrue(sources <= farmer, sources - farmer)
        self.assertTrue(sources <= schema, sources - schema)

    def test_the_copies_are_all_prefixed_and_none_is_the_link(self):
        for target in projection.MIRRORED_PROFILE_FIELDS.values():
            self.assertTrue(target.startswith("farmer_"))
            self.assertNotEqual(target, "farmer_uuid")

    def test_the_mirror_writes_only_identity_name_and_the_declared_copies(self):
        text = (SOURCE / "farmer_reference/projection.py").read_text(encoding="utf-8")
        proposed = re.search(r"proposed = \{(.*?)\}", text, re.S).group(1)
        self.assertEqual(set(re.findall(r'"(\w+)":', proposed)),
                         {"farmer_id", "fayda_fan_id", "link_foundational_id", "farmer_name"})


if __name__ == "__main__":
    unittest.main()
