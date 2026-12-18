"""A Farmer's status follows the Farmer Registry's profile notice (record status section)."""
import unittest
from pathlib import Path

from sqlalchemy import String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from openg2p_registry_cropsown_extension.farmer_reference import status

FARMER = "FR-0123456789"
SEEDS = Path(__file__).parents[1] / "src" / "openg2p_registry_cropsown_extension" / "meta_data"


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    __tablename__ = "farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    functional_record_id: Mapped[str] = mapped_column(String, nullable=True)
    record_status: Mapped[str] = mapped_column(String)


def notice(record_status, farmer_id=FARMER):
    return {"event_type": "farmer-registry.farmer-profile.v1", "farmer_id": farmer_id,
            "farmer_reference": {"farmer_id": farmer_id, "record_status": record_status}}


class StatusFromNoticeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        self.original_model = status._farmer_model
        status._farmer_model = lambda: Farmer
        self.requests = []

    async def asyncTearDown(self):
        status._farmer_model = self.original_model
        await self.engine.dispose()

    async def follow(self, farmers, message):
        async def create(session, internal_record_id, new_status):
            self.requests.append((internal_record_id, new_status))
        async with self.sessions.begin() as session:
            session.add_all([Farmer(internal_record_id=i, functional_record_id=f, record_status=s)
                             for i, f, s in farmers])
        async with self.sessions() as session:
            return await status.follow_notice_status(session, message, create)

    async def test_deactivation_is_applied(self):
        self.assertTrue(await self.follow([("a", FARMER, "ACTIVE")], notice("INACTIVE")))
        self.assertEqual(self.requests, [("a", "INACTIVE")])

    async def test_reactivation_is_applied(self):
        self.assertTrue(await self.follow([("a", FARMER, "INACTIVE")], notice("ACTIVE")))
        self.assertEqual(self.requests, [("a", "ACTIVE")])

    async def test_same_status_is_ignored(self):
        self.assertFalse(await self.follow([("a", FARMER, "INACTIVE")], notice("INACTIVE")))
        self.assertEqual(self.requests, [])

    async def test_other_values_are_ignored(self):
        for value in ("ARCHIVED", "", None, 5, "active"):
            self.assertFalse(await self.follow([], notice(value)))
        self.assertEqual(self.requests, [])

    async def test_unknown_or_archived_farmer_is_ignored(self):
        self.assertFalse(await self.follow([("b", FARMER, "ARCHIVED")], notice("INACTIVE")))
        self.assertFalse(await self.follow([], notice("INACTIVE", "FR-9999999999")))
        self.assertEqual(self.requests, [])

    async def test_notice_without_a_profile_is_ignored(self):
        self.assertFalse(await self.follow([], {"farmer_id": FARMER}))
        self.assertEqual(self.requests, [])


class StatusPolicyTests(unittest.TestCase):
    def test_status_section_uses_the_same_approval_policy_as_the_identity_section(self):
        text = (SEEDS / "awe-integration" / "g2p_registry_awe_policy_configurations.sql").read_text()
        rows = [line for line in text.splitlines() if "verified-update-skips-review" in line]
        sections = {"cropsown_farmer_identity_section_01", "cropsown_farmer_record_header"}
        self.assertEqual({s for s in sections for line in rows if s in line}, sections)


if __name__ == "__main__":
    unittest.main()


class IngestGateTests(unittest.IsolatedAsyncioTestCase):
    """Only a verified sender's profile notice reaches the status change."""

    async def run_gate(self, message, verified, sender):
        from unittest import mock
        from openg2p_registry_cropsown_extension.farmer_reference import ingest

        service = object.__new__(ingest.FarmerIngestService)
        with mock.patch.object(ingest, "get_async_session_maker") as maker, \
                mock.patch.object(ingest, "follow_notice_status", mock.AsyncMock(return_value=False)) as follow:
            maker.return_value.return_value.__aenter__ = mock.AsyncMock()
            maker.return_value.return_value.__aexit__ = mock.AsyncMock(return_value=False)
            await service._follow_status({"body": {"message": {"payload": message}}}, verified, sender)
        return follow

    async def test_verified_profile_notice_is_followed(self):
        follow = await self.run_gate(notice("INACTIVE"), True, "PARTNER_X")
        follow.assert_awaited_once()

    async def test_unverified_or_other_notices_are_not(self):
        for message, verified, sender in ((notice("INACTIVE"), False, "PARTNER_X"),
                                          (notice("INACTIVE"), True, None),
                                          ({**notice("INACTIVE"), "event_type": "other"}, True, "PARTNER_X")):
            follow = await self.run_gate(message, verified, sender)
            follow.assert_not_awaited()
