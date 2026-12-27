"""A land from the Farmer Registry goes through the four forms unchanged: save, Submit, approval, the live
and history rows, the texts the record is found by, the record sent out and the reporting views.

Three kinds of land: with the codes of region to kebele; with a kebele name only and nothing above it; and
one without an area, soil or ownership. None has a latitude or longitude. A row without a Land ID is refused.

Real PostgreSQL, the register metadata and the platform's own services and ingest task; only the approval
workflow and Master Data are stood in for. Runs in the metadata rehearsal (FARMER_TEST_DATABASE_URL)."""
import importlib
import json
import os
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

pytest.importorskip("openg2p_registry_core")
from jinja2 import Environment  # noqa: E402
from sqlalchemy import select, text  # noqa: E402

PACKAGE = "openg2p_registry_cropsown_extension"
SOURCE = Path(importlib.import_module(PACKAGE).__file__).parent
VIEWS = Path(__file__).resolve().parents[2] / "docker/db-seed/reporting_views.sql"
FARMER, FAN = "FR-0000000001", "1111222233334444"
CROP_SOWN = "6b06a95a-9a6c-5a33-a33d-c1625716c59c"
SEASON = {"crop_year": "2026", "production_season": "SEASON_MEHER"}

WORDS = {"soil_fertility_type": "Fairly good", "ownership_type": "Family land", "land_area": 5,
         "latitude": None, "longitude": None}
CODES = {"region": "ET04", "zone": "ET0404", "woreda": "ET040404", "kebele": "40404888003"}
NAME_ONLY = {"region": None, "zone": None, "woreda": None, "kebele": "Example 01"}
LANDS = {"codes": {**CODES, "land_id": "9657"},
         "kebele_name": {**NAME_ONLY, "land_id": "9658"},
         "gaps": {**NAME_ONLY, "land_id": "9659", "land_area": None, "soil_fertility_type": None,
                  "ownership_type": None}}
PLACE = ("region", "zone", "woreda", "kebele")

# The stage's model and what its row says besides the land.
FORMS = {
    "planning": ("Planning", {"season": "SEASON_MEHER", "planned_area": 2}),
    "cultivation": ("Cultivation", {
        "season": "SEASON_MEHER", "actual_crop_area": 2, "actual_cultivation_date": "2026-07-10"}),
    "sowing": ("Sowing", {"season": "SEASON_MEHER", "cluster_status": ["INDEPENDENT"], "area_sown": 2,
                          "sowing_date": "2026-07-20"}),
    "harvest": ("Harvest", {"season": "SEASON_MEHER", "cluster_status": ["INDEPENDENT"],
                            "area_harvested": 2, "qty_harvested": 8, "harvest_date": "2026-10-20"}),
}
ANSWER = {"cultivation": "is_planning_record_created", "sowing": "is_land_recorded", "harvest": "is_land_recorded"}


def form_row(stage, **values):
    """What the form saves for a land taken with Yes; `values` replace or add."""
    return {"commodity": "faba_bean", "plot_category": "ANNUAL_CROP", "is_plot_not_registered": False, **WORDS,
            **({ANSWER[stage]: True} if stage in ANSWER else {}), **FORMS[stage][1], **values}


class CropFormsCase(unittest.IsolatedAsyncioTestCase):
    """The four forms of the register metadata on a PostgreSQL schema of its own, with one farmer."""

    async def asyncSetUp(self):
        from openg2p_fastapi_common.context import async_session_maker, dbengine
        from sqlalchemy.ext.asyncio import async_sessionmaker

        self.fixture = importlib.import_module("native_db_fixture").NativeDbFixture()
        await self.fixture.asyncSetUp()
        self.addAsyncCleanup(self.fixture.asyncTearDown)
        self.models = importlib.import_module("openg2p_registry_extensions.register_domain.models")
        self.sessions = async_sessionmaker(self.fixture.engine, expire_on_commit=False)
        for variable, value in ((dbengine, self.fixture.engine), (async_session_maker, self.sessions)):
            self.addCleanup(variable.set, variable.get())
            variable.set(value)
        await self.replay(sorted((SOURCE / "meta_data/register-metadata").glob("*.sql")))
        await self.prepare()

    async def replay(self, paths):
        async with self.fixture.engine.begin() as connection:
            raw = await connection.get_raw_connection()
            for path in paths:
                sql = path.read_text(encoding="utf-8")
                for name in ('"public".', "public."):
                    sql = sql.replace(name, '"' + self.fixture.schema + '".')
                await raw.driver_connection.execute(sql)

    async def prepare(self):
        from openg2p_registry_core.models import G2PIntakeFormUITab, G2PIntakeFormUITabSection, G2PRegisterSection
        from openg2p_registry_core.services import G2PAttributeValueValidator, G2PAweIntegrationService
        from openg2p_registry_core.services.intake_form_data_service import G2PIntakeFormDataService

        self.service = G2PIntakeFormDataService.get_component()
        self.sections = {}  # stage -> (form, {section mnemonic: section})
        async with self.sessions.begin() as session:
            session.add(self.models.G2PRegisterFarmer(
                internal_record_id=str(uuid4()), functional_record_id=FARMER, farmer_id=FARMER, fayda_fan_id=FAN,
                farmer_name="Made Up", record_name="Made Up", search_text="made up", record_status="ACTIVE",
                created_by="test", created_at=datetime(2026, 1, 1), last_approved_by="test",
                last_approved_at=datetime(2026, 1, 1)))
            bound = (await session.execute(select(G2PIntakeFormUITab.form_id, G2PRegisterSection).join(
                G2PIntakeFormUITabSection, G2PIntakeFormUITabSection.tab_id == G2PIntakeFormUITab.tab_id).join(
                G2PRegisterSection, G2PRegisterSection.section_id == G2PIntakeFormUITabSection.section_id))).all()
            forms = {}
            for form_id, section in bound:
                forms.setdefault(form_id, {})[section.section_mnemonic] = section
            for stage in FORMS:
                self.sections[stage] = next((form_id, sections) for form_id, sections in forms.items()
                                            if f"cs_{stage}_details" in sections)

        # Master Data's lists hold codes only, for every list the forms name.
        validator = G2PAttributeValueValidator.get_component()
        codes = {}
        for _, sections in self.sections.values():
            for section in sections.values():
                for field, attribute in validator.field_map_from_ui_schema(section.section_ui_schema).items():
                    if field in ("soil_fertility_type", "ownership_type", "plot_category"):
                        codes[attribute] = {"ANNUAL_CROP"}
        self.assertEqual(len(codes), 3)
        for patched in (patch.object(type(validator), "enabled", True),
                        patch.object(validator, "_load", AsyncMock(return_value=codes)),
                        patch.object(G2PAweIntegrationService.get_component(), "start_intake_submission_workflow",
                                     AsyncMock())):
            patched.start()
            self.addCleanup(patched.stop)

    async def save(self, stage, rows, source=None, submission_id=None):
        """An intake of the stage, saved section by section: by a person in the portal, or, with a source, by the
        ingest worker, which creates the submission first."""
        form_id, sections = self.sections[stage]
        season = next(name for name in sections if name.endswith("intake_season"))
        record_id = str(uuid4())
        async with self.sessions.begin() as session:
            if source:
                submission_id = (await self.service.create_submission_with_session(
                    form_id, CROP_SOWN, source, "partner", None, "system", session)).submission_id
            for name, payload in (("crop_farmer_lookup", [{"farmer_id": FARMER, "fayda_fan_id": FAN,
                                                           "internal_record_id": record_id}]),
                                  (season, [{**SEASON, "internal_record_id": record_id}]),
                                  (f"cs_{stage}_details", rows)):
                submission = await self.service.save_intake_form_submission_with_session(
                    submission_id, sections[name].section_id, [dict(row) for row in payload],
                    sections[name].section_register_id, form_id, CROP_SOWN, "test", session)
                # The platform's own is the second and one random digit: two in one second can be the same.
                submission.application_reference = "land-" + uuid4().hex
                submission_id = submission.submission_id
        return submission_id

    async def problems(self, submission_id):
        async with self.sessions() as session:
            checked = await self.service.validate_submission_for_approval_with_session(submission_id, session)
        return [issue.message for issue in checked.issues]

    async def approved(self, stage, land):
        """The stage's form filled with this land, saved, validated, submitted, approved and ingested."""
        submission_id = await self.save(stage, [form_row(stage, **land)])
        self.assertEqual(await self.problems(submission_id), [])
        await self.submit(submission_id)
        await self.approve(submission_id)
        return submission_id

    async def submit(self, submission_id):
        async with self.sessions.begin() as session:
            await self.service.finalize_submission_with_session(submission_id, session, bearer_token="test")

    async def approve(self, submission_id):
        """The approval, then the ingest task that writes the live rows."""
        worker = importlib.import_module("openg2p_registry_celery_worker.tasks.intake_form_register_ingest_worker")
        async with self.sessions.begin() as session:
            await self.service.approve_submission_with_session(submission_id, session, "approver")
        with patch.object(worker, "_session_maker", self.sessions):
            await worker._process_submission_async(submission_id)

    async def rows(self, session, prefix, stage, **where):
        model = getattr(self.models, prefix + FORMS[stage][0])
        return (await session.execute(select(model).filter_by(**where))).scalars().all()


@unittest.skipUnless(os.environ.get("FARMER_TEST_DATABASE_URL"), "Requires disposable PostgreSQL")
class FarmerRegistryLandSavedTests(CropFormsCase):
    async def check_kind(self, kind):
        land = LANDS[kind]
        expected = {**WORDS, **land}
        shown = {}
        for stage in FORMS:
            with self.subTest(stage=stage):
                submission_id = await self.approved(stage, land)
                async with self.sessions() as session:
                    (intake,) = await self.rows(session, "G2PIntakeForm", stage, submission_id=submission_id)
                    (live,) = await self.rows(session, "G2PRegister", stage)
                    (history,) = await self.rows(session, "G2PRegisterHistory", stage)
                    for table, record in (("intake", intake), ("live", live), ("history", history)):
                        columns = record.__table__.columns.keys()
                        for field, value in expected.items():
                            if field in columns:
                                self.assertEqual(getattr(record, field), value, f"{table} {field}")
                    self.assertIn("faba_bean", live.record_name)
                    self.assertIn("faba_bean", live.search_text)
                    self.assertNotIn("None", live.record_name + live.search_text)
                    self.assertIn(land["land_id"], live.search_text)
                    shown[stage] = {field: getattr(live, field) for field in PLACE}
        self.assertEqual(shown, {stage: {field: land[field] for field in PLACE} for stage in FORMS})
        await self.check_sent_and_reported(land)

    async def check_sent_and_reported(self, land):
        from openg2p_registry_core.models import G2PRegisterDefinition
        from openg2p_registry_core.services.g2p_register_hierarchical_service import G2PRegisterHierarchicalService

        async with self.sessions() as session:
            (root,) = (await session.execute(select(self.models.G2PRegisterCropSown).filter_by(
                record_status="ACTIVE"))).scalars().all()
            definition = await session.get(G2PRegisterDefinition, CROP_SOWN)
            record = await G2PRegisterHierarchicalService().enrich_record_hierarchy(definition, root, session)
        template = Environment().from_string(
            (SOURCE / "templates/openg2p_cropsown_to_dci.json.j2").read_text(encoding="utf-8"))
        sent = json.loads(template.render(expanded=json.loads(json.dumps(record, default=str))))
        self.assertNotIn("None", json.dumps(sent))

        await self.replay([VIEWS])
        async with self.sessions() as session:
            for stage in FORMS:
                (reported,) = (await session.execute(text(f"SELECT * FROM cs_rpt_{stage}"))).mappings().all()
                # The reports show the place of the crop record, never the land's kebele name as a code.
                self.assertEqual({key: value for key, value in reported.items()
                                  if key.startswith(PLACE) and value is not None}, {})

    async def test_a_land_with_all_four_codes(self):
        await self.check_kind("codes")

    async def test_a_land_with_a_kebele_name_only(self):
        await self.check_kind("kebele_name")

    async def test_a_land_without_an_area_soil_or_ownership(self):
        await self.check_kind("gaps")

    async def test_a_row_without_a_land_id_is_refused(self):
        from openg2p_registry_core.errors import G2PRegistryException

        for stage in FORMS:
            with self.subTest(stage=stage), self.assertRaises(G2PRegistryException) as refused:
                await self.approved(stage, {**LANDS["kebele_name"], "land_id": None})
            self.assertIn("Land ID", refused.exception.message)
