"""A database made by an earlier release gets the columns and column types the models have now.

create_migrate() only creates missing tables, so without the start-up steps in app.py a column added to a
model is missing on every existing database and each save or read of that table fails.
"""
import asyncio
import importlib
import os
import re
import unittest
from pathlib import Path
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
if os.environ.get("FARMER_TEST_DATABASE_URL"):
    importlib.import_module("native_db_fixture")  # loads the platform and the extension once
    app = importlib.import_module("openg2p_registry_extensions.app")
    from openg2p_fastapi_common.context import dbengine

PREFIXES = ("g2p_register_", "g2p_register_history_", "g2p_intake_form_")
# What every register row must have.
BASE = "search_text, created_by, created_at, last_approved_at, last_approved_by, record_status"
BASE_VALUES = "'x', 'test', now(), now(), 'test', 'ACTIVE'"
LAND_ROWS = [prefix + name for prefix in PREFIXES for name in ("plannings", "cultivations", "sowings", "harvests")]


@unittest.skipUnless(os.environ.get("FARMER_TEST_DATABASE_URL"), "Requires isolated PostgreSQL")
class ExistingDatabaseUpgradeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.url = os.environ["FARMER_TEST_DATABASE_URL"]
        self.schema = "oan_ref_test_" + uuid4().hex
        control = create_async_engine(self.url)
        async with control.begin() as conn:
            await conn.execute(text(f'CREATE SCHEMA "{self.schema}"'))
        await control.dispose()
        self.engine = create_async_engine(
            self.url, connect_args={"server_settings": {"search_path": self.schema}})
        self.previous_engine = dbengine.get()
        dbengine.set(self.engine)
        for name in app.MODEL_NAMES:
            await getattr(app.models, name).create_migrate()
        await importlib.import_module("openg2p_registry_extensions.full_export").FullExportLog.create_migrate()

    async def asyncTearDown(self):
        dbengine.set(self.previous_engine)
        await self.engine.dispose()
        assert re.fullmatch("oan_ref_test_[0-9a-f]{32}", self.schema)
        control = create_async_engine(self.url)
        async with control.begin() as conn:
            await conn.execute(text(f'DROP SCHEMA "{self.schema}" CASCADE'))
        await control.dispose()

    async def run_sql(self, *statements):
        async with self.engine.begin() as conn:
            for statement in statements:
                await conn.execute(text(statement))

    async def rows(self, statement):
        async with self.engine.connect() as conn:
            return [tuple(row) for row in await conn.execute(text(statement))]

    async def columns(self):
        return {(table, column): kind for table, column, kind in await self.rows(
            "SELECT table_name, column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = current_schema()")}

    async def migrate(self):
        # The start-up command: migrate_database runs its own event loop, on an engine of its own.
        def start_up():
            engine = create_async_engine(
                self.url, connect_args={"server_settings": {"search_path": self.schema}})
            dbengine.set(engine)
            app.Initializer.migrate_database(None, None)
        await asyncio.to_thread(start_up)

    async def test_start_up_brings_an_older_database_up_to_the_models(self):
        current = await self.columns()
        # A database from before Kebele (other) and the multi-selects, holding rows.
        await self.run_sql(
            *(f"ALTER TABLE {table} DROP COLUMN other_kebele" for table in LAND_ROWS),
            *(f"ALTER TABLE {prefix}cultivations ALTER COLUMN land_prep_method TYPE varchar" for prefix in PREFIXES),
            *(f"ALTER TABLE {prefix}infestations ALTER COLUMN disease_type TYPE varchar" for prefix in PREFIXES),
            "ALTER TABLE g2p_register_plannings ADD COLUMN retired_field varchar",
            f"INSERT INTO g2p_register_plannings (internal_record_id, kebele, retired_field, {BASE}) "
            f"VALUES ('p1', 'ET0101', 'kept', {BASE_VALUES})",
        )
        self.assertNotEqual(await self.columns(), current)

        await self.migrate()

        upgraded = await self.columns()
        self.assertEqual(upgraded.pop(("g2p_register_plannings", "retired_field")), "character varying")
        self.assertEqual(upgraded, current)
        self.assertEqual(
            await self.rows("SELECT internal_record_id::text, kebele, other_kebele, retired_field "
                            "FROM g2p_register_plannings"), [("p1", "ET0101", None, "kept")])

        await self.migrate()  # a second start changes nothing
        upgraded[("g2p_register_plannings", "retired_field")] = "character varying"
        self.assertEqual(await self.columns(), upgraded)

    async def test_every_register_gets_its_missing_columns(self):
        for name in app.MODEL_NAMES:
            model = getattr(app.models, name)
            column = next(c.name for c in model.__table__.columns if not c.primary_key and c.nullable)
            with self.subTest(model=name, column=column):
                await self.run_sql(f'ALTER TABLE "{model.__table__.name}" DROP COLUMN "{column}" CASCADE')
                self.assertEqual(await app.add_missing_columns(model), [column])
                self.assertEqual(await app.add_missing_columns(model), [])

    async def test_a_missing_table_is_left_to_create_migrate(self):
        await self.run_sql("DROP TABLE g2p_register_plannings CASCADE")
        self.assertEqual(await app.add_missing_columns(app.models.G2PRegisterPlanning), [])

    async def test_text_becomes_a_list_of_codes(self):
        stored = {"a": "'RUST'", "b": "'RUST , BLIGHT'", "c": "' '", "d": "NULL", "e": "'[\"RUST\"]'"}
        await self.run_sql(
            "ALTER TABLE g2p_register_infestations ALTER COLUMN disease_type TYPE varchar",
            *(f"INSERT INTO g2p_register_infestations (internal_record_id, disease_type, {BASE}) "
              f"VALUES ('{key}', {value}, {BASE_VALUES})" for key, value in stored.items()))
        model = app.models.G2PRegisterInfestation
        self.assertTrue(await app.convert_text_to_list(model, "disease_type"))
        self.assertFalse(await app.convert_text_to_list(model, "disease_type"))
        self.assertEqual(
            await self.rows("SELECT disease_type::text FROM g2p_register_infestations ORDER BY internal_record_id"),
            [('["RUST"]',), ('["RUST", "BLIGHT"]',), (None,), (None,), ('["RUST"]',)])

    async def test_upgrade_files_can_run_before_the_api_and_again(self):
        await self.run_sql(*(f"ALTER TABLE {table} DROP COLUMN other_kebele" for table in LAND_ROWS))
        files = sorted((Path(app.__file__).parent / "meta_data/zz-upgrades").glob("*.sql"))
        self.assertTrue(files)
        for _ in range(2):
            async with self.engine.begin() as conn:
                driver = (await conn.get_raw_connection()).driver_connection
                for path in files:
                    # The files name the public schema; this test owns only its own.
                    await driver.execute(path.read_text(encoding="utf-8").replace('"public".', ""))
        columns = await self.columns()
        self.assertEqual([t for t in LAND_ROWS if (t, "other_kebele") not in columns], [])


if __name__ == "__main__":
    unittest.main()
