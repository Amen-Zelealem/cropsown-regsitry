"""Every Crop Sown intake form starts with Farmer lookup: Farmer ID and the Fayda Alias Number (FAN).

The metadata replays (register metadata, then the overlays that run after it) must
leave exactly two widgets on the first section of each of the four intake forms,
retire the old Farmer Identity bindings, and stay identical on a second replay.
Either one is enough at submission. The blank section can be saved as a draft; the server checks identity at submission.
through the native intake service stores them as typed.
"""

import importlib
import os
import unittest
from pathlib import Path
from uuid import uuid4

import pytest

pytest.importorskip("openg2p_registry_core")

PACKAGE = "openg2p_registry_cropsown_extension"
REGISTER = "6b06a95a-9a6c-5a33-a33d-c1625716c59c"
LOOKUP = "crop_farmer_lookup"
OLD = {"cropsown_intake_record_section_01", "cropsown_common_intake_record_section_01"}
TABS = {
    "8bd9fe3b-bb8c-4d5d-9f57-f7b5542050b8": "cropsown_intake_season_section_01",
    "29ec34f5-24f7-4007-b8f0-32acc1bc1952": "cropsown_common_intake_season_section_01",
    "56ce9d3d-eb8d-44b5-b175-ff9189ac1c3a": "cropsown_common_intake_season_section_01",
    "01d306ec-d50e-4d73-9bc4-7199b6654eb4": "cropsown_common_intake_season_section_01",
}
META = Path(importlib.import_module(PACKAGE).__file__).parent / "meta_data"


def widgets(node):
    if isinstance(node, dict):
        if "widget" in node:
            yield node
        for value in node.values():
            yield from widgets(value)
    elif isinstance(node, list):
        for value in node:
            yield from widgets(value)


@unittest.skipUnless(os.environ.get("FARMER_TEST_DATABASE_URL"), "Requires disposable PostgreSQL")
class FarmerLookupSectionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.fixture = importlib.import_module("native_db_fixture").NativeDbFixture()
        await self.fixture.asyncSetUp()

    async def asyncTearDown(self):
        await self.fixture.asyncTearDown()

    async def replay(self):
        paths = sorted((META / "register-metadata").glob("*.sql"))
        async with self.fixture.engine.begin() as connection:
            raw = await connection.get_raw_connection()
            for path in paths:
                sql = (path.read_text(encoding="utf-8")
                       .replace('"public".', '"' + self.fixture.schema + '".')
                       .replace("public.", '"' + self.fixture.schema + '".'))
                await raw.driver_connection.execute(sql)

    async def bindings(self):
        from openg2p_registry_core.models import G2PIntakeFormUITabSection
        from sqlalchemy import select
        async with self.fixture.sessions() as session:
            return sorted((await session.execute(select(
                G2PIntakeFormUITabSection.tab_id, G2PIntakeFormUITabSection.section_id,
                G2PIntakeFormUITabSection.section_order))).all())

    async def test_every_intake_starts_with_two_fields_and_saves_fan_or_fin(self):
        from openg2p_registry_core.models import G2PIntakeFormUITab, G2PRegisterSection
        from sqlalchemy import select

        await self.replay()
        first = await self.bindings()
        await self.replay()
        self.assertEqual(await self.bindings(), first)

        for tab_id, season in TABS.items():
            ordered = [section for tab, section, _ in sorted(first, key=lambda row: row[2]) if tab == tab_id]
            self.assertEqual(ordered[:2], [LOOKUP, season], tab_id)
            self.assertEqual(sorted(order for tab, _, order in first if tab == tab_id),
                             list(range(1, len(ordered) + 1)))
        self.assertFalse(OLD & {section for _, section, _ in first})

        from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService
        service = G2PIntakeFormDataService.get_component()
        root = importlib.import_module("openg2p_registry_extensions.register_domain.models").G2PIntakeFormCropSown
        async with self.fixture.sessions.begin() as session:
            section = await session.get(G2PRegisterSection, LOOKUP)
            self.assertEqual(section.section_mnemonic, LOOKUP)
            fields = [w for w in widgets(section.section_ui_schema)]
            self.assertEqual([w["widget-id"] for w in fields], ["farmer_id", "fayda_fan_id"])
            self.assertTrue(all(w["widget"] == "text" for w in fields))
            # Neither carries a required mark; submitting checks that one of the two is filled.
            self.assertEqual([w["widget-required"] for w in fields], [False, False])
            self.assertTrue(all(not w.get("widget-data-options") for w in fields))
            self.assertEqual([w["widget-label"] for w in fields], ["Farmer ID", "Fayda Alias Number (FAN)"])
            self.assertEqual(fields[1]["widget-data-placeholder"], "16-digit FAN")
            self.assertEqual(fields[1]["widget-data-tooltip"], "The 16-digit Fayda Alias Number, not the 12-digit Fayda ID.")
            self.assertEqual(section.section_ui_schema["section-title"], "Enter Farmer ID or FAN (one of the two is required)")
            self.assertNotIn("FIN", str(section.section_ui_schema))
            self.assertNotIn("identity_verification", str(section.section_ui_schema))

            tab = await session.get(G2PIntakeFormUITab, "8bd9fe3b-bb8c-4d5d-9f57-f7b5542050b8")
            for farmer_id, typed, fan in (("FR-0000000001", "0012 3456 7890 1234", "0012345678901234"),
                                          ("", "0012 3456 7890 1234", "0012345678901234"),
                                          ("FR-0000000001", "", None)):
                submission = await service.save_intake_form_submission_with_session(
                    None, LOOKUP, [{"farmer_id": farmer_id, "fayda_fan_id": typed}],
                    section.section_register_id, tab.form_id, REGISTER, "synthetic-lookup-test", session)
                submission.application_reference = "lookup-" + uuid4().hex
                await session.flush()
                row = (await session.execute(select(root).where(
                    root.submission_id == submission.submission_id))).scalar_one()
                self.assertEqual(row.farmer_id or "", farmer_id)
                self.assertEqual(row.fayda_fan_id, fan)
