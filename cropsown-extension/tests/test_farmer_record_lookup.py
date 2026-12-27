"""A farmer's earlier crop records are found by Farmer ID, and by FAN only where a record or the submission
has no Farmer ID yet; two farmers are never mixed. Real PostgreSQL, rows as the web form, ODK and file
import send them, through Planning, Cultivation, Sowing and Harvest.

The database tests run in the native metadata rehearsal (FARMER_TEST_DATABASE_URL)."""
import importlib
import json
import os
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from jinja2 import Environment

pytest.importorskip("openg2p_registry_core")
from native_db_fixture import NativeDbFixture  # noqa: E402
from sqlalchemy import text  # noqa: E402

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
models = importlib.import_module(PACKAGE + ".register_domain.models")
services = PACKAGE + ".register_domain.services."
intake = importlib.import_module(services + "crop_intake_service")
checks = importlib.import_module(services + "cropsown_intake_validation_service")
REGISTER = importlib.import_module(services + "g2p_register_domain_service_crop_sown")
TEMPLATES = Path(checks.__file__).resolve().parents[2] / "templates"

F, X = "FR-0000000001", "1111222233334444"  # the farmer and their FAN
G, Y = "FR-0000000002", "5555666677778888"  # another farmer
SEASON = {"crop_year": "2026", "production_season": "SEASON_MEHER"}
SENT = {"both": (F, X), "farmer_id_only": (F, None), "fan_only": (None, X)}
SAVED = {"both": (F, X), "old_fan_only": (None, X), "farmer_id_only": (F, None)}
STAGES = ["planning", "cultivation", "sowing", "harvest"]
MODEL = {"planning": "Planning", "cultivation": "Cultivation", "sowing": "Sowing", "harvest": "Harvest"}
BASE = {"land_id": "9657", "commodity": "faba_bean", "season": "SEASON_MEHER"}
EARLIER = {"planning": {**BASE, "land_area": 30, "planned_area": 10, "planned_date": "2026-08-01"},
           "cultivation": {**BASE, "land_area": 30, "actual_crop_area": 20,
                           "actual_cultivation_date": "2026-09-15"},
           "sowing": {**BASE, "area_sown": 10, "sowing_date": "2026-10-01", "cluster_status": ["INDEPENDENT"]},
           "harvest": {**BASE, "area_harvested": 8, "harvest_date": "2026-10-18",
                       "cluster_status": ["INDEPENDENT"]}}


def web(stage, farmer_id, fan):
    independent = {"cluster_status": ["INDEPENDENT"], "is_land_recorded": True}
    row = {"planning": EARLIER["planning"],
           "cultivation": {**BASE, "land_area": 30, "actual_crop_area": 10, "is_planning_record_created": True,
                           "actual_cultivation_date": "2026-09-20"},
           "sowing": {**EARLIER["sowing"], **independent},
           "harvest": {**EARLIER["harvest"], **independent, "qty_harvested": 8}}[stage]
    return {"farmer_id": farmer_id, "fayda_fan_id": fan}, dict(row)


def odk(stage, farmer_id, fan):
    window = {"start_month": 6, "start_day": 1, "end_month": 11, "end_day": 30}
    land = {"land_info_id": "9657", "crop_name_id": "faba_bean"}
    section, key, row = {
        "planning": ("cs_planning_details", "planning", {**land, **window, "land_area": 30,
                     "crop_planned_inputs": {"planned_area": 10}}),
        "cultivation": ("cs_cultivation_details", "cult_land_prep", {**land, **window, "land_area": 30,
                        "is_planning_record_created": "yes", "crop_actual_inputs": {"actual_crop_area": 10}}),
        "sowing": ("cs_sowing_details", "sowing_details", {"cluster_status_ids": "independent",
                   "independant_details": {**land, "is_land_recorded": "yes", "area_sown": 10,
                                           "sowing_date_gc": "2026-10-01"}}),
        "harvest": ("cs_harvest_details", "harvesting", {"cluster_status_ids": "independent",
                    "independant_details": {"is_land_recorded": "yes", "land_info_id": "9657",
                                            "actual_crop_name": "faba_bean", "independent_area_harvested": 8,
                                            "independent_harvest_date": "2026-10-18",
                                            "independent_qty_harvested": 8}})}[stage]
    data = {"farmer_identity": {"farmer_id": farmer_id or "", "fayda_id": fan or ""},
            "production_season_info": SEASON, "__system": {"submissionDate": "2026-10-20T08:00:00Z"}, key: [row]}
    template = Environment().from_string((TEMPLATES / "odk_to_crop_intake.j2").read_text(encoding="utf-8"))
    result = json.loads(template.render(expanded=data))
    return result["crop_farmer_lookup"][0], result[section][0]


def file_import(stage, farmer_id, fan):
    form, section, columns = {
        "planning": ("planning", "cs_planning_details",
                     {"season": "SEASON_MEHER", "land_area": "30", "planned_area": "10"}),
        "cultivation": ("cultivation", "cs_cultivation_details",
                        {"season": "SEASON_MEHER", "land_area": "30", "actual_crop_area": "10",
                         "is_planning_record_created": "yes"}),
        "sowing": ("sowing", "cs_sowing_details",
                   {"season": "SEASON_MEHER", "area_sown": "10", "sowing_date": "2026-10-01",
                    "cluster_status": "INDEPENDENT", "is_land_recorded": "yes"}),
        "harvest": ("harvesting", "cs_harvest_details",
                    {"area_harvested": "8", "qty_harvested": "8", "harvest_date": "2026-10-18",
                     "cluster_status": "INDEPENDENT", "is_land_recorded": "yes"})}[stage]
    flat = {"farmer_id": farmer_id or "", "fayda_id": fan or "", **SEASON, "land_id": "9657",
            "commodity": "faba_bean", **columns}
    template = (TEMPLATES / f"crop_file_import_{form}_intake.j2").read_text(encoding="utf-8")
    result = json.loads(Environment().from_string(template).render(expanded=flat))
    return result["crop_farmer_lookup"][0], result[section][0]


CHANNELS = {"web": web, "odk": odk, "file_import": file_import}


@pytest.mark.parametrize("channel", CHANNELS)
@pytest.mark.parametrize("stage", STAGES)
def test_each_channel_sends_the_identity_it_was_given(channel, stage):
    for farmer_id, fan in SENT.values():
        identity, row = CHANNELS[channel](stage, farmer_id, fan)
        assert (identity.get("farmer_id"), identity.get("fayda_fan_id")) == (farmer_id, fan)
        assert row["land_id"] == "9657" or row.get("cluster_land_id") == "9657"


def fit(column, value):
    """A payload value as the column stores it."""
    kind = column.type.python_type
    if value is None:
        return None
    if kind in (date, datetime) and isinstance(value, str):
        return kind.fromisoformat(value) if value else None
    if kind is str and isinstance(value, (list, tuple)):
        return ",".join(value)
    if kind in (str, int, float) and not isinstance(value, (list, dict)):
        return kind(value)
    return value


class FarmerRecordLookupDatabaseTests(NativeDbFixture):
    async def add(self, session, model, **values):
        data = {}
        for column in model.__table__.columns:
            if column.name in values:
                data[column.name] = fit(column, values[column.name])
            elif not column.nullable and column.default is None and column.server_default is None:
                kind = column.type.python_type
                data[column.name] = {str: uuid4().hex, int: 0, float: 0.0, bool: False, dict: {}, list: [],
                                     date: date(2026, 1, 1), datetime: datetime(2026, 1, 1)}.get(kind)
                if getattr(column.type, "enums", None):
                    data[column.name] = column.type.enums[0]
        row = model(**data)
        session.add(row)
        await session.flush()
        return row

    async def reset(self, session, farmers=((F, X), (G, Y))):
        for name in ["CropSown", *MODEL.values(), "Cluster", "CultivationCluster", "Infestation", "Production"]:
            for prefix in ("G2PRegister", "G2PIntakeForm"):
                await session.execute(text(f"DELETE FROM {getattr(models, prefix + name).__tablename__}"))
        await session.execute(text("DELETE FROM g2p_register_farmers"))
        for farmer_id, fan in farmers:
            await self.add(session, models.G2PRegisterFarmer, functional_record_id=farmer_id,
                           fayda_fan_id=fan, record_status="ACTIVE")

    async def record(self, session, farmer_id, fan, stages=(), **changes):
        """An approved crop record with its earlier stage rows."""
        record_id = str(uuid4())
        await self.add(session, models.G2PRegisterCropSown, internal_record_id=record_id, farmer_id=farmer_id,
                       fayda_fan_id=fan, record_status="ACTIVE", **{**SEASON, **changes})
        for stage in stages:
            await self.add(session, getattr(models, "G2PRegister" + MODEL[stage]), **EARLIER[stage],
                           link_internal_record_id=record_id, record_status="ACTIVE")
        return record_id

    async def submission(self, session, identity):
        submission_id = str(uuid4())
        await self.add(session, models.G2PIntakeFormCropSown, **SEASON, submission_id=submission_id,
                       farmer_id=identity.get("farmer_id"), fayda_fan_id=identity.get("fayda_fan_id"))
        return submission_id

    async def save(self, session, stage, submission_id, row):
        module = importlib.import_module(services + "g2p_register_domain_service_" + stage)
        service = getattr(module, "G2PRegisterDomainService" + MODEL[stage])()
        tokens = (intake.submission_ctx.set(submission_id), intake.session_ctx.set(session))
        try:
            await service.validate_domain_attributes([dict(row)])
        finally:
            intake.submission_ctx.reset(tokens[0])
            intake.session_ctx.reset(tokens[1])

    async def refusal(self, session, stage, submission_id, row):
        with self.assertRaises(Exception) as caught:
            async with session.begin_nested():
                await self.save(session, stage, submission_id, row)
        return getattr(caught.exception, "message", str(caught.exception))

    async def case(self, channel, stage, sent, saved):
        identity, row = CHANNELS[channel](stage, *sent)
        earlier = STAGES[:STAGES.index(stage)]
        async with self.sessions() as session:
            await self.reset(session)
            parent = await self.record(session, *saved, stages=earlier)
            await self.record(session, G, Y, stages=earlier)  # another farmer, same Land ID
            submission_id = await self.submission(session, identity)

            found = await checks.get_master_records_for_submission(session, submission_id)
            self.assertEqual(found[0], [parent])
            await self.save(session, stage, submission_id, row)
            if stage != "planning":
                # A form row may carry another total area; marked as the templates mark theirs, it may not.
                changed = {**row, "land_area": 20, "is_land_recorded": False}
                if channel == "web":
                    await self.save(session, stage, submission_id, changed)
                    changed["sync_id"] = "INGESTED"
                self.assertIn("Total land area (20", await self.refusal(session, stage, submission_id, changed))

            # Ingest after approval: Submit has given the intake its Farmer ID; it joins the record.
            root = await self.add(session, models.G2PRegisterCropSown, **SEASON, farmer_id=F,
                                  fayda_fan_id=identity.get("fayda_fan_id"), record_status="ACTIVE")
            child = await self.add(session, getattr(models, "G2PIntakeForm" + MODEL[stage]), **row,
                                   submission_id=submission_id, link_internal_record_id=root.internal_record_id)
            await REGISTER.G2PRegisterDomainServiceCropSown().post_ingest(REGISTER.CROP_SOWN_REGISTER_ID, root, session)
            await session.flush()
            await session.refresh(child)
            self.assertEqual(child.link_internal_record_id, parent)

    async def test_every_channel_and_stage_finds_and_joins_the_earlier_record(self):
        for channel in CHANNELS:
            for stage in STAGES:
                for sent_name, sent in SENT.items():
                    for saved_name, saved in SAVED.items():
                        with self.subTest(channel=channel, stage=stage, sent=sent_name, saved=saved_name):
                            await self.case(channel, stage, sent, saved)

    async def found(self, session, farmer_id, fan):
        return await checks.farmer_records(session, farmer_id, fan, **{"crop_year": "2026", "season": "SEASON_MEHER"})

    async def test_two_farmers_are_never_mixed(self):
        async with self.sessions() as session:
            await self.reset(session)
            others = await self.record(session, G, X)  # another farmer's record under this FAN
            self.assertEqual(await self.found(session, F, X), [])
            self.assertEqual(await self.found(session, None, X), [])  # the FAN is now two farmers'
            self.assertEqual(await self.found(session, G, None), [others])

            await self.reset(session, farmers=((F, X), (G, X)))  # one FAN on two local farmers
            await self.record(session, None, X)
            for farmer_id, fan in ((F, X), (F, None), (None, X)):
                self.assertEqual(await self.found(session, farmer_id, fan), [], (farmer_id, fan))

            await self.reset(session)
            await self.record(session, None, Y)  # the other farmer's old record
            self.assertEqual(await self.found(session, F, None), [])
            self.assertEqual(await self.found(session, F, X), [])

    async def test_without_a_local_farmer_and_across_years(self):
        async with self.sessions() as session:
            await self.reset(session, farmers=())
            old = await self.record(session, None, X)
            self.assertEqual(await self.found(session, F, X), [old])
            self.assertEqual(await self.found(session, None, X), [old])
            self.assertEqual(await self.found(session, F, None), [])  # nothing says the FAN is this farmer's
            linked = await self.record(session, F, X, crop_year="2025")  # one that does
            self.assertEqual(await self.found(session, F, None), [old])
            self.assertEqual(sorted(await checks.farmer_records(session, F, None)), sorted([old, linked]))

    async def test_the_season_window_comes_from_this_farmers_planning_of_that_year_and_season(self):
        service = importlib.import_module(services + "g2p_register_domain_service_cultivation")
        window = service.G2PRegisterDomainServiceCultivation()._resolve_season_bounds
        async with self.sessions() as session:
            await self.reset(session)

            async def planned(farmer_id, fan, year, day, **changes):
                record_id = await self.record(session, farmer_id, fan, crop_year=year, **changes)
                await self.add(session, models.G2PRegisterPlanning, **EARLIER["planning"], start_gc=day,
                               end_gc=day, link_internal_record_id=record_id, record_status="ACTIVE")

            row = {"land_id": "9657", "submission_id": await self.submission(session, {"farmer_id": F})}
            await planned(G, Y, "2026", "2026-07-01")  # another farmer, same Land ID
            self.assertEqual(await window(row, session), (None, None))
            await planned(F, X, "2025", "2025-07-01")  # this farmer, the year before
            await planned(F, X, "2026", "2026-02-01", production_season="SEASON_BELG")  # another season
            self.assertEqual(await window(row, session), (None, None))
            await planned(None, X, "2026", "2026-07-15")  # this farmer's old record, FAN only
            self.assertEqual(await window(row, session), (date(2026, 7, 15), date(2026, 7, 15)))

    async def test_an_old_fan_only_record_keeps_its_land_location(self):
        check = importlib.import_module(services + "land_location").validate_farmer_land_locations
        async with self.sessions() as session:
            await self.reset(session)
            for farmer_id, fan, region in ((None, X, "ET04"), (G, Y, "ET07")):  # one Land ID, two farmers
                record_id = await self.record(session, farmer_id, fan)
                await self.add(session, models.G2PRegisterPlanning, **EARLIER["planning"], region=region,
                               link_internal_record_id=record_id, record_status="ACTIVE")
            submission_id = await self.submission(session, {"farmer_id": F})
            row = {"land_id": "9657", "sync_id": "INGESTED"}  # marked, as an ODK or file row is
            await check(session, [{**row, "region": "ET04"}], submission_id, "cultivations")
            with self.assertRaises(Exception) as caught:
                await check(session, [{**row, "region": "ET07"}], submission_id, "cultivations")
            self.assertIn("Region 'ET04'", getattr(caught.exception, "message", str(caught.exception)))
