"""Count actual native widgets after full/repeated seed; never hide duplicates."""
import importlib
import os
import unittest
from collections import Counter
from copy import deepcopy
from pathlib import Path

PRODUCT = "cropsown"
IDS = {"farmer_id", "fayda_fin", "fayda_fan_id"}


def widgets(node):
    if isinstance(node, dict):
        if "widget" in node:
            yield node
        for value in node.values():
            yield from widgets(value)
    elif isinstance(node, list):
        for value in node:
            yield from widgets(value)


def assert_identity(test, ui):
    counts = Counter(w.get("widget-id") for w in widgets(ui))
    test.assertEqual(counts, Counter({key: 1 for key in IDS}))


class WidgetCounterTests(unittest.TestCase):
    def test_real_duplicate_is_rejected_instead_of_counting_distinct_ids(self):
        ui = {"panels": [{"widgets": [{"widget": "text", "widget-id": key} for key in sorted(IDS)]}]}
        assert_identity(self, ui)
        ui["panels"][0]["widgets"].append(deepcopy(ui["panels"][0]["widgets"][0]))
        with self.assertRaises(AssertionError):
            assert_identity(self, ui)


@unittest.skipUnless(os.environ.get("FARMER_TEST_DATABASE_URL"), "Requires disposable PostgreSQL")
class PopupIdentityMetadataTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.fixture = importlib.import_module("native_db_fixture").NativeDbFixture()
        await self.fixture.asyncSetUp()

    async def asyncTearDown(self):
        await self.fixture.asyncTearDown()

    async def replay(self, paths):
        async with self.fixture.engine.begin() as connection:
            raw = await connection.get_raw_connection()
            for path in paths:
                sql = path.read_text(encoding="utf-8").replace('"public".', '"'+self.fixture.schema+'".').replace("public.", '"'+self.fixture.schema+'".')
                await raw.driver_connection.execute(sql)

    async def snapshot(self):
        from sqlalchemy import select
        from openg2p_registry_core.models import G2PRegisterSection
        async with self.fixture.sessions() as session:
            return {row.section_id: deepcopy(row.section_ui_schema) for row in
                    (await session.execute(select(G2PRegisterSection))).scalars()}

    async def test_full_seed_replay_preserves_all_form_contracts(self):
        from openg2p_registry_core.models import G2PIntakeFormUITabSection, G2PRegisterUITabSection
        from sqlalchemy import select
        package = importlib.import_module("openg2p_registry_"+PRODUCT+"_extension")
        paths = sorted((Path(package.__file__).parent/"meta_data/register-metadata").glob("*.sql"))
        await self.replay(paths)
        first = await self.snapshot()
        for _ in range(2):
            await self.replay(paths)
            current = await self.snapshot()
            self.assertEqual(current, first)
            for section in ("cropsown_intake_record_section_01", "cropsown_common_intake_record_section_01"):
                assert_identity(self, current[section])
                fan = next(w for w in widgets(current[section]) if w.get("widget-id") == "fayda_fan_id")
                self.assertNotEqual(fan.get("widget-readonly"), True)
                self.assertNotEqual(fan.get("widget"), "display")
            async with self.fixture.sessions() as session:
                intake = set((await session.execute(select(G2PIntakeFormUITabSection.section_id))).scalars())
                registered = set((await session.execute(select(G2PRegisterUITabSection.section_id))).scalars())
            self.assertIn("crop_farmer_lookup", intake)
            for section in intake | registered:
                for w in widgets(current[section]):
                    path = w.get("widget-data-path")
                    if w.get("widget-id") == "fayda_fin" or isinstance(path, str) and path.endswith(".fayda_fin"):
                        self.assertEqual(w.get("widget"), "display")
                        self.assertIs(w.get("widget-readonly"), True)
                        self.assertIs(w.get("widget-required"), False)
            record = PRODUCT+"_"+PRODUCT+"_record_section_01"
            self.assertIn(record, registered)
            counts = Counter(w.get("widget-id") for w in widgets(current[record]))
            for identity_id in IDS:
                self.assertEqual(counts[identity_id], 1, (record, identity_id, counts))
            self.assertTrue(any(w.get("widget-id") == "farmer_name" for w in widgets(current[record])))
