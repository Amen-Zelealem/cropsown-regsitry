"""A crop record is linked to the local Farmer (master register) only when exactly one active Farmer has its Farmer ID."""
import unittest
from unittest.mock import patch

from sqlalchemy import String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from openg2p_registry_cropsown_extension.register_domain import models
from openg2p_registry_cropsown_extension.register_domain.services.g2p_register_domain_service_crop_sown import (
    G2PRegisterDomainServiceCropSown)

FARMER = "FR-0123456789"


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    __tablename__ = "farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    functional_record_id: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)


class Crop:
    def __init__(self, farmer_id, link=None):
        self.farmer_id, self.link_internal_record_id = farmer_id, link


class LinkTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def link(self, farmers, crop):
        async with self.sessions.begin() as session:
            session.add_all([Farmer(internal_record_id=i, functional_record_id=f, record_status=s) for i, f, s in farmers])
        async with self.sessions() as session:
            before = crop.link_internal_record_id
            service = object.__new__(G2PRegisterDomainServiceCropSown)
            with patch.object(models, "G2PRegisterFarmer", Farmer):
                await service._link_local_farmer(crop, session)
            return crop.link_internal_record_id != before

    async def test_the_one_active_farmer_becomes_the_parent(self):
        crop = Crop(FARMER)
        self.assertTrue(await self.link([("f1", FARMER, "ACTIVE"), ("f2", "FR-0000000002", "ACTIVE")], crop))
        self.assertEqual(crop.link_internal_record_id, "f1")

    async def test_a_second_pass_changes_nothing(self):
        crop = Crop(FARMER, link="f1")
        self.assertFalse(await self.link([("f1", FARMER, "ACTIVE")], crop))

    async def test_a_wrong_link_is_corrected(self):
        crop = Crop(FARMER, link="old")
        self.assertTrue(await self.link([("f1", FARMER, "ACTIVE")], crop))
        self.assertEqual(crop.link_internal_record_id, "f1")

    async def test_no_local_farmer_leaves_the_link_empty(self):
        crop = Crop(FARMER)
        self.assertFalse(await self.link([("f2", "FR-0000000002", "ACTIVE")], crop))
        self.assertIsNone(crop.link_internal_record_id)

    async def test_an_inactive_farmer_is_not_linked(self):
        crop = Crop(FARMER)
        self.assertFalse(await self.link([("f1", FARMER, "INACTIVE")], crop))
        self.assertIsNone(crop.link_internal_record_id)

    async def test_two_active_farmers_with_the_id_are_ambiguous_and_not_linked(self):
        crop = Crop(FARMER)
        self.assertFalse(await self.link([("f1", FARMER, "ACTIVE"), ("f2", FARMER, "ACTIVE")], crop))
        self.assertIsNone(crop.link_internal_record_id)

    async def test_a_record_without_a_farmer_id_is_not_linked(self):
        for blank in (None, ""):
            crop = Crop(blank)
            self.assertFalse(await self.link([], crop))
            self.assertIsNone(crop.link_internal_record_id)
