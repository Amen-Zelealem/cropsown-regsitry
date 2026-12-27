"""ODK and file rows keep every check of the land and crop, also when they answer "Is plot registered?"; rows a
person enters or corrects in the portal take the land as the Farmer Registry holds it.

The templates mark their rows in sync_id; a row without the mark is a form row. The ODK and file rows are what
their templates make of an answer. Real PostgreSQL, see test_farmer_registry_land_saved.py."""
import importlib
import json
import os
import unittest
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("openg2p_registry_core")
from jinja2 import Environment  # noqa: E402
from sqlalchemy import select, update  # noqa: E402

from test_farmer_registry_land_saved import (  # noqa: E402
    ANSWER, CODES, CROP_SOWN, FAN, FARMER, FORMS, NAME_ONLY, PACKAGE, SEASON, SOURCE, CropFormsCase, form_row,
)

LISTED = "ANNUAL_CROP"  # the only code the stand-in Master Data has on the land's lists
LAND = {**CODES, "soil_fertility_type": LISTED, "ownership_type": LISTED, "land_area": 5, "commodity": "CROP_TEFF"}
NO_AREA = {"land_area": None}
CLUSTERED = {"cluster_status": ["CLUSTERED"], "cluster_name": "FPC", "cluster_season": "SEASON_MEHER",
             "area_sown": None, "sowing_date": None, "commodity": None, "land_id": None, "cluster_area_sown": 2,
             "is_land_recorded": None, "is_cluster_land_recorded": False}
YES, NO = {"yes": True}, {"yes": False}

# Name: (records approved before, the stage, its rows, what ODK and file rows are told).
CASES = {
    "another total area": ([("planning", {})], "cultivation", [{**NO, "land_area": 3}],
                           "is not the Total land area"),
    "another region": ([("planning", {})], "cultivation", [{**NO, "region": "ET07"}], None),
    "a crop nobody recorded": ([("cultivation", NO)], "sowing", [{**NO, "commodity": "CROP_MAIZE"}],
                               "is not recorded for Land ID"),
    "soil outside the list": ([], "planning", [{"soil_fertility_type": "Medium"}], "not a value of SOIL_FERTILITY"),
    "ownership outside the list": ([], "sowing", [{**NO, "ownership_type": "Family land"}], "not a value of LAND_OWNERSHIP_TYPE"),
    "no total area": ([], "cultivation", [{**NO, **NO_AREA}], "Enter Total land area first"),
    "clustered without a total area": ([], "sowing", [{**NO, **NO_AREA, **CLUSTERED}],
                                       "Enter Total cultivated area first"),
    "a harvest only sowing holds": ([("sowing", NO)], "harvest", [YES], "No planning or cultivation record found"),
    "a sown crop only planning holds": (
        [("planning", {}), ("cultivation", {**NO, "commodity": "CROP_MAIZE"})], "sowing", [YES],
        "is not recorded for Land ID"),
    "a harvested crop only planning holds": (
        [("planning", {}), ("sowing", {**NO, "commodity": "CROP_MAIZE"})], "harvest", [YES],
        "is not recorded for Land ID"),
    "a land that grew since the plan": ([("planning", {"land_area": 2})], "sowing",
                                        [{**NO, "land_area": 3, "area_sown": 3}], "Total land area"),
    "rows with two total areas": ([], "planning", [
        {"land_area": 2, "planned_area": 1.5}, {"land_area": 3, "planned_area": 1.4, "commodity": "CROP_MAIZE"}],
        "exceeds"),
}


def rendered(template, stage, answers):
    text = (SOURCE / "templates" / template).read_text(encoding="utf-8")
    return json.loads(Environment().from_string(text).render(expanded=answers))[f"cs_{stage}_details"]


def odk(stage, rows):
    """The intake rows the ODK template makes of these answers, "Is plot registered?" among them."""
    def word(value):
        return None if value is None else "yes" if value else "no"

    def details(row):
        answers = {
            "is_plot_registered": word(not row["is_plot_not_registered"]), "land_info_id": row["land_id"],
            "land_area": row["land_area"], "land_category": row["plot_category"], "crop_name_id": row["commodity"],
            "ownership_type": row["ownership_type"], "soil_fertility": row["soil_fertility_type"],
            "region_name_id": row["region"], "zone_name_id": row["zone"], "woreda_name_id": row["woreda"],
            "kebele_id": row["kebele"], "start_month": 6, "start_day": 1, "end_month": 11, "end_day": 30}
        if stage in ANSWER:
            answers[ANSWER[stage]] = word(row[ANSWER[stage]])
        if stage == "planning":
            return {**answers, "crop_planned_inputs": {"crop_planned_area": row["planned_area"]}}
        if stage == "cultivation":
            return {**answers, "crop_actual_inputs": {"actual_crop_area": row["actual_crop_area"]},
                    "crop_details": {"crop_name_id": row["commodity"], "collected_gc": row["actual_cultivation_date"]}}
        if row["cluster_status"] == ["CLUSTERED"]:
            return {"cluster_status_ids": "clustered", "clustered_details": {
                "cluster_land_info_id": row["cluster_land_id"], "cluster_name": row["cluster_name"],
                "cluster_area_sown": row["cluster_area_sown"], "is_cluster_land_recorded": "no"},
                "independant_details": {"is_plot_registered": answers["is_plot_registered"]}}
        used = ({"area_sown": row["area_sown"], "sowing_date_gc": row["sowing_date"]} if stage == "sowing" else
                {"actual_crop_name": row["commodity"], "independent_area_harvested": row["area_harvested"],
                 "independent_harvest_date": row["harvest_date"], "independent_qty_harvested": row["qty_harvested"]})
        return {"cluster_status_ids": "independent", "independant_details": {**answers, **used}}

    table = {"planning": "planning", "cultivation": "cult_land_prep", "sowing": "sowing_details",
             "harvest": "harvesting"}[stage]
    return rendered("odk_to_crop_intake.j2", stage, {
        "farmer_identity": {"farmer_id": FARMER, "fayda_id": FAN}, "production_season_info": SEASON,
        "__system": {"submissionDate": "2026-11-20T08:00:00Z"}, table: [details(row) for row in rows]})


def file(stage, rows):
    """The intake row the file template makes of one line with these columns."""
    form = {"harvest": "harvesting"}.get(stage, stage)
    (row,) = rows
    cells = {key: {True: "yes", False: "no"}.get(value, value) if isinstance(value, bool) else
             ";".join(value) if isinstance(value, list) else str(value)
             for key, value in row.items() if value is not None and (stage, key) != ("harvest", "season")}
    return rendered(f"crop_file_import_{form}_intake.j2", stage,
                    {"farmer_id": FARMER, "fayda_id": FAN, **SEASON, **cells})


@pytest.mark.parametrize("stage", FORMS)
def test_every_template_marks_the_rows_of_the_four_stages(stage):
    """iFarm: test_ifarm_intake.py. What a sender writes in sync_id does not count."""
    row = form_row(stage, **LAND, land_id="L1")
    assert [made["sync_id"] for made in odk(stage, [row, row])] == ["INGESTED"] * 2
    assert file(stage, [row])[0]["sync_id"] == "INGESTED"
    crop = {"crop_type": "CROP_TEFF", "harvest_date": "2026-10-20", "sync_id": "other"}
    sent = {"farm_details": {"farm_identifier": "L1"}, "crop_production_details": [crop, crop]}
    assert [made["sync_id"] for made in rendered("dci_to_openg2p_cropsown.json.j2", stage, sent)] == ["INGESTED"] * 2


@pytest.mark.parametrize("schema", ["G2PIntakeFormSchemaPlanning", "G2PRegisterSchemaPlanning"])
def test_an_area_of_zero_holds_no_plan_on_a_marked_row_only(schema):
    schemas = importlib.import_module(PACKAGE + ".register_domain.schemas.planning")
    check = getattr(schemas, schema).validate_planned_area
    row = {"land_area": 0, "planned_area": 2}
    assert check(row) == row
    with pytest.raises(ValueError, match="cannot be greater than total land area"):
        check({**row, "sync_id": "INGESTED"})


@unittest.skipUnless(os.environ.get("FARMER_TEST_DATABASE_URL"), "Requires disposable PostgreSQL")
class CropChecksByChannelTests(CropFormsCase):
    def row(self, stage, land_id, values):
        """A form row of the land; `yes` is the answer about the earlier record."""
        values = {**LAND, "land_id": land_id, **values}
        yes = values.pop("yes", None)
        if stage in ANSWER and yes is not None:
            values = {ANSWER[stage]: yes, **values}
        row = form_row(stage, **values)
        if row.get("cluster_status") == ["CLUSTERED"]:
            # The form hides the Independent columns, the plot question among them.
            row = {**row, "land_id": None, "cluster_land_id": land_id}
        return row

    async def cases(self):
        """(name, stage, form rows, refusal) of each case, with its earlier records approved."""
        for number, (name, (earlier, stage, rows, refusal)) in enumerate(CASES.items(), 1):
            land_id = f"L{number}"
            for before, values in earlier:
                await self.approved(before, self.row(before, land_id, values))
            yield name, stage, [self.row(stage, land_id, values) for values in rows], refusal

    async def assert_refused(self, refusal, call):
        try:
            await call
        except Exception as error:  # noqa: BLE001 - a refusal is the platform's exception or the schema's
            self.assertIn(refusal, getattr(error, "message", None) or str(error))
        else:
            self.fail(f"saved, not refused with: {refusal}")

    async def test_odk_and_file_rows_keep_every_check(self):
        async for name, stage, rows, refusal in self.cases():
            for channel in (odk, file):
                if channel is file and len(rows) > 1:
                    continue  # a line of a file is an intake of its own
                with self.subTest(case=name, channel=channel.__name__):
                    call = self.save(stage, channel(stage, rows), "PARTNER")
                    if refusal is None:
                        self.assertEqual(await self.problems(await call), [])
                    else:
                        await self.assert_refused(refusal, call)

    async def test_a_form_row_takes_the_land_as_it_is(self):
        async for name, stage, rows, _ in self.cases():
            with self.subTest(case=name):
                if rows[0].get("cluster_status") == ["CLUSTERED"]:
                    rows = [{key: value for key, value in row.items()
                             if key != "is_plot_not_registered" and value is not None} for row in rows]
                self.assertEqual(await self.problems(await self.save(stage, rows)), [])

    async def test_a_harvest_reads_the_area_of_its_own_land_in_a_sowing_row_with_two(self):
        """The Sowing row holds plot Y with 3 hectares and, as its clustered land, plot X, planned with 5."""
        await self.approved("planning", self.row("planning", "X", {}))
        both = {"cluster_status": ["INDEPENDENT", "CLUSTERED"], "cluster_land_id": "X", "cluster_name": "FPC",
                "cluster_season": "SEASON_MEHER", "cluster_area_hectare": 5, "cluster_area_sown": 1,
                "cluster_sowing_date": "2026-07-01", "is_cluster_land_recorded": False}
        await self.approved("sowing", self.row("sowing", "Y", {**NO, "land_area": 3, "area_sown": 1, **both}))
        own = self.row("harvest", "X", {**NO, "area_harvested": 3})
        with self.subTest("an ODK row with its own total area"):
            self.assertEqual(await self.problems(await self.sent("harvest", [own])), [])
        with self.subTest("an ODK row with the total area of the other plot"):
            await self.assert_refused("(5 hectares) in Planning", self.sent("harvest", [{**own, "land_area": 3}]))
        read = self.row("harvest", "X", {**YES, **NO_AREA, "area_harvested": 4})
        with self.subTest("a form row that takes the total area of the earlier record"):
            self.assertEqual(await self.problems(await self.save("harvest", [read])), [])
        with self.subTest("a form row with more than that area"):
            await self.assert_refused("in Planning for Land ID 'X'",
                                      self.save("harvest", [{**read, "area_harvested": 5.5}]))

    async def live(self, stage, land_id, prefix="G2PRegister"):
        async with self.sessions() as session:
            (row,) = await self.rows(session, prefix, stage, land_id=land_id)
        return row

    async def sent(self, stage, rows, channel=odk):
        return await self.save(stage, channel(stage, rows), "PARTNER")

    async def test_a_land_with_an_area_of_zero_goes_through_approval(self):
        await self.approved("planning", self.row("planning", "L1", {"land_area": 0}))
        for land_id, channel in (("L2", odk), ("L3", file)):
            with self.subTest(channel=channel.__name__):
                waiting = await self.sent("planning", [self.row("planning", land_id, {"land_area": 0})], channel)
                await self.submit(waiting)
                await self.approve(waiting)
                self.assertEqual((await self.live("planning", land_id)).land_area, 0)

    async def test_the_live_row_keeps_the_mark_and_nobody_finds_it_by_it(self):
        for number, stage in enumerate(FORMS):
            for channel in (odk, file):
                land_id = f"{channel.__name__}{number}"
                with self.subTest(stage=stage, channel=channel.__name__):
                    waiting = await self.sent(stage, [self.row(stage, land_id, NO if stage in ANSWER else {})], channel)
                    self.assertEqual(await self.problems(waiting), [])
                    await self.submit(waiting)
                    await self.approve(waiting)
                    for prefix in ("G2PRegister", "G2PRegisterHistory"):
                        self.assertEqual((await self.live(stage, land_id, prefix)).sync_id, "INGESTED")
                    row = await self.live(stage, land_id)
                    self.assertNotIn("INGESTED", row.search_text + row.record_name)

    async def test_an_intake_submitted_before_there_was_a_mark_is_approved(self):
        await self.approved("planning", self.row("planning", "L0", {}))
        for number, stage in enumerate(FORMS):
            for channel in (odk, file):
                for answer in ((YES, NO) if stage in ANSWER else ({},)):
                    land_id = "L0" if answer is YES else f"{channel.__name__}{number}"
                    with self.subTest(stage=stage, channel=channel.__name__, answer=answer):
                        waiting = await self.sent(stage, [self.row(stage, land_id, answer)], channel)
                        await self.submit(waiting)
                        model = getattr(self.models, "G2PIntakeForm" + FORMS[stage][0])
                        async with self.sessions.begin() as session:
                            await session.execute(update(model).where(
                                model.submission_id == waiting).values(sync_id=None))
                        async with self.sessions() as session:
                            (before,) = await self.rows(session, "G2PIntakeForm", stage, submission_id=waiting)
                        self.assertEqual(await self.problems(waiting), [])
                        await self.approve(waiting)
                        async with self.sessions() as session:
                            (row,) = await self.rows(session, "G2PRegister", stage,
                                                     internal_record_id=before.internal_record_id)
                        self.assertIsNone(row.sync_id)
                        for field in ("land_id", "commodity", "land_area", "kebele", "soil_fertility_type"):
                            self.assertEqual(getattr(row, field), getattr(before, field), field)

    async def opened(self, stage, submission_id):
        """The rows of the intake as the portal is given them."""
        async with self.sessions() as session:
            submission = await self.service._get_submission_or_error(submission_id, session)
            sections = await self.service._build_section_payloads(submission, session)
        section_id = self.sections[stage][1][f"cs_{stage}_details"].section_id
        return next(section.records for section in sections if section.section_id == section_id)

    async def save_again(self, stage, submission_id, rows):
        """Save of the rows in the portal: it sends each row whole."""
        form_id, sections = self.sections[stage]
        section = sections[f"cs_{stage}_details"]
        async with self.sessions.begin() as session:
            await self.service.save_intake_form_submission_with_session(
                submission_id, section.section_id, rows, section.section_register_id, form_id, CROP_SOWN, "staff",
                session)

    async def test_a_row_keeps_its_rules_when_a_person_saves_its_intake_again(self):
        await self.approved("planning", self.row("planning", "L1", {}))
        await self.approved("planning", self.row("planning", "L2", {}))
        for channel in (odk, file):
            intake = await self.sent("cultivation", [self.row("cultivation", "L1", NO)], channel)
            (row,) = await self.opened("cultivation", intake)
            row["edit_action"] = "UPDATE"
            with self.subTest("saved as it is", channel=channel.__name__):
                await self.save_again("cultivation", intake, [row])
                self.assertEqual((await self.opened("cultivation", intake))[0]["sync_id"], "INGESTED")
            with self.subTest("changed", channel=channel.__name__):
                await self.assert_refused("is not the Total land area", self.save_again(
                    "cultivation", intake, [{**row, "land_area": 3}]))
            with self.subTest("a row the person adds", channel=channel.__name__):
                added = self.row("cultivation", "L2", {**NO, "land_area": 3, "soil_fertility_type": "Medium"})
                await self.save_again("cultivation", intake, [row, {**added, "edit_action": "CREATE"}])
                self.assertEqual({kept["land_id"]: kept["sync_id"] for kept in await self.opened(
                    "cultivation", intake)}, {"L1": "INGESTED", "L2": None})
                self.assertEqual(await self.problems(intake), [])
            with self.subTest("the mark left out", channel=channel.__name__):
                await self.save_again("cultivation", intake, [
                    {**{key: value for key, value in row.items() if key != "sync_id"}, "land_area": 3}])
                self.assertIn("is not the Total land area", " ".join(await self.problems(intake)))

    async def test_validate_checks_an_odk_intake_as_one(self):
        waiting = await self.sent("cultivation", [self.row("cultivation", "L1", {**NO, "land_area": 3})])
        self.assertEqual(await self.problems(waiting), [])
        await self.approved("planning", self.row("planning", "L1", {}))
        self.assertIn("is not the Total land area", " ".join(await self.problems(waiting)))

    async def test_a_kebele_name_from_a_form_does_not_refuse_codes_later(self):
        await self.approved("planning", self.row("planning", "L1", NAME_ONLY))
        for channel in (odk, file):
            with self.subTest(channel=channel.__name__):
                rows = channel("cultivation", [self.row("cultivation", "L1", NO)])
                self.assertEqual(rows[0]["kebele"], CODES["kebele"])
                await self.save("cultivation", rows, "PARTNER")

    async def correct(self, live, values, source):
        """A change request on a live Cultivation row: made by a person in the portal, or by the ingest worker."""
        from openg2p_registry_core.models import G2PRegisterChangeRequest, G2PRegisterUITabSection
        from openg2p_registry_core.schemas import ChangePayload, ChangeRequestRequestPayload
        from openg2p_registry_core.services import G2PAweIntegrationService, G2PChangeRequestWorkerService
        from openg2p_registry_core.services.g2p_register_change_request_service import G2PRegisterChangeRequestService

        section = self.sections["cultivation"][1]["cs_cultivation_details"]
        async with self.sessions.begin() as session:
            # One request at a time waits on a record: the one before is decided.
            await session.execute(update(G2PRegisterChangeRequest).values(approval_status="REJECTED"))
            tab_id = (await session.execute(select(G2PRegisterUITabSection.tab_id).where(
                G2PRegisterUITabSection.section_id == section.section_id))).scalars().first()
        request = ChangeRequestRequestPayload(
            register_id=CROP_SOWN, tab_id=tab_id, section_id=section.section_id,
            section_register_id=section.section_register_id, internal_record_id=live.link_internal_record_id,
            change_payload=[ChangePayload(**{
                **values, "edit_action": "UPDATE", "internal_record_id": live.internal_record_id,
                "link_internal_record_id": live.link_internal_record_id})])
        with patch.object(G2PAweIntegrationService.get_component(), "start_change_request_workflow", AsyncMock()):
            if source is None:
                return await G2PRegisterChangeRequestService.get_component().create_change_request(
                    request, source_partner_id="staff", created_by="staff")
            async with self.sessions.begin() as session:
                worker = G2PChangeRequestWorkerService.get_component() or G2PChangeRequestWorkerService()
                return await worker.create_change_request(
                    request, session, source_partner_id="partner", created_by="system", change_request_source=source)

    async def test_a_correction_by_a_person_in_the_portal_follows_the_rules_of_the_form(self):
        lands = [{"soil_fertility_type": "Medium"}, NO_AREA]
        for number, land in enumerate(lands * 2):
            with self.subTest(land=land, record="ODK" if number < 2 else "form"):
                land_id = f"L{number}"
                row = self.row("cultivation", land_id, NO)
                if number < 2:
                    waiting = await self.sent("cultivation", [row])
                    await self.submit(waiting)
                    await self.approve(waiting)
                else:
                    await self.approved("cultivation", row)
                values = {**self.row("cultivation", land_id, {**NO, **land}), "actual_crop_area": 1.5}
                request = await self.correct(await self.live("cultivation", land_id), values, None)
                self.assertEqual(request.change_request_source, "STAFF_PORTAL")

    async def test_a_correction_cannot_set_the_mark(self):
        await self.approved("cultivation", self.row("cultivation", "L1", NO))
        live = await self.live("cultivation", "L1")
        for source in (None, "PARTNER"):
            with self.subTest(source=source):
                await self.assert_refused("not allowed by section", self.correct(
                    live, {**self.row("cultivation", "L1", NO), "sync_id": "INGESTED"}, source))
