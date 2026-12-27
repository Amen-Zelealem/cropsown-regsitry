"""The migration column conversion serializes concurrent API starts on PostgreSQL."""
import asyncio
import importlib
import json
import multiprocessing
import os
import sys
import unittest
from types import SimpleNamespace
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL = os.environ.get("FARMER_TEST_DATABASE_URL")
if DATABASE_URL:
    importlib.import_module("native_db_fixture")
    app = importlib.import_module("openg2p_registry_extensions.app")
    from openg2p_fastapi_common.context import dbengine


def convert_in_process(url, schema, table, columns, start, results):
    """Run the production conversion function in a separate process."""
    try:
        if "openg2p_registry_extensions" not in sys.modules:
            package = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
            sys.modules["openg2p_registry_extensions"] = importlib.import_module(package)
        conversion_app = importlib.import_module("openg2p_registry_extensions.app")
        from openg2p_fastapi_common.context import dbengine as process_dbengine

        engine = create_async_engine(url, connect_args={"server_settings": {"search_path": schema}})
        process_dbengine.set(engine)
        start.wait(timeout=30)

        async def convert():
            model = SimpleNamespace(__table__=SimpleNamespace(name=table))
            try:
                return [await conversion_app.convert_text_to_list(model, column) for column in columns]
            finally:
                await engine.dispose()

        results.put(("ok", asyncio.run(convert())))
    except BaseException as error:
        results.put(("error", repr(error)))


@unittest.skipUnless(DATABASE_URL, "Requires isolated PostgreSQL")
class StartupColumnStepLockTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.schema = "oan_ref_test_" + uuid4().hex
        self.control = create_async_engine(DATABASE_URL)
        async with self.control.begin() as connection:
            await connection.execute(text(f'CREATE SCHEMA "{self.schema}"'))

    async def asyncTearDown(self):
        self.assertRegex(self.schema, r"^oan_ref_test_[0-9a-f]{32}$")
        async with self.control.begin() as connection:
            await connection.execute(text(f'DROP SCHEMA "{self.schema}" CASCADE'))
        await self.control.dispose()

    async def setup_legacy_table(self):
        engine = create_async_engine(DATABASE_URL,
            connect_args={"server_settings": {"search_path": self.schema}})
        async with engine.begin() as connection:
            await connection.execute(text(
                'CREATE TABLE startup_columns (id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, '
                'first_value text, second_value text)'))
            for value in (None, "", "   ", "WHEAT", "A, B ,C", '["X", "Y"]'):
                await connection.execute(text(
                    "INSERT INTO startup_columns (first_value, second_value) VALUES (:first, :second)"),
                    {"first": value, "second": value})
        await engine.dispose()

    def run_concurrent_conversions(self, table, columns):
        context = multiprocessing.get_context("spawn")
        start = context.Barrier(4)
        results = context.Queue()
        processes = [context.Process(target=convert_in_process,
            args=(DATABASE_URL, self.schema, table, columns, start, results)) for _ in range(4)]
        for process in processes:
            process.start()
        outcomes = [results.get(timeout=90) for _ in processes]
        for process in processes:
            process.join(timeout=30)
            self.assertFalse(process.is_alive(), "conversion worker did not exit")
            self.assertEqual(process.exitcode, 0)
        self.assertTrue(all(kind == "ok" for kind, _ in outcomes), outcomes)
        return [value for _, value in outcomes]

    async def test_four_simultaneous_starts_convert_each_text_column_once(self):
        await self.setup_legacy_table()
        outcomes = self.run_concurrent_conversions("startup_columns", ["first_value", "second_value"])
        self.assertEqual([sum(row[index] for row in outcomes) for index in range(2)], [1, 1])
        engine = create_async_engine(DATABASE_URL,
            connect_args={"server_settings": {"search_path": self.schema}})
        async with engine.connect() as connection:
            types = await connection.execute(text(
                "SELECT column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = current_schema() AND table_name = 'startup_columns' "
                "AND column_name IN ('first_value', 'second_value') "
                "ORDER BY column_name"))
            values = list(await connection.execute(text(
                "SELECT first_value::text, second_value::text FROM startup_columns ORDER BY id")))
            self.assertEqual(list(types), [("first_value", "jsonb"), ("second_value", "jsonb")])
            expected = [None, None, None, ["WHEAT"], ["A", "B", "C"], ["X", "Y"]]
            decoded = lambda value: None if value is None else json.loads(value)
            self.assertEqual([decoded(row[0]) for row in values], expected)
            self.assertEqual([decoded(row[1]) for row in values], expected)
        await engine.dispose()

    async def test_four_simultaneous_starts_leave_jsonb_columns_unchanged(self):
        await self.setup_legacy_table()
        engine = create_async_engine(DATABASE_URL,
            connect_args={"server_settings": {"search_path": self.schema}})
        async with engine.begin() as connection:
            await connection.execute(text(
                "ALTER TABLE startup_columns ALTER COLUMN first_value TYPE jsonb USING "
                "CASE WHEN first_value IS NULL OR btrim(first_value) = '' THEN NULL "
                "WHEN left(btrim(first_value), 1) = '[' THEN first_value::jsonb "
                "ELSE to_jsonb(string_to_array(regexp_replace(btrim(first_value), ' *, *', ',', 'g'), ',')) END"))
            await connection.execute(text(
                "ALTER TABLE startup_columns ALTER COLUMN second_value TYPE jsonb USING "
                "CASE WHEN second_value IS NULL OR btrim(second_value) = '' THEN NULL "
                "WHEN left(btrim(second_value), 1) = '[' THEN second_value::jsonb "
                "ELSE to_jsonb(string_to_array(regexp_replace(btrim(second_value), ' *, *', ',', 'g'), ',')) END"))
        async with engine.connect() as connection:
            before = list(await connection.execute(text(
                "SELECT first_value::text, second_value::text FROM startup_columns ORDER BY id")))
        await engine.dispose()
        outcomes = self.run_concurrent_conversions("startup_columns", ["first_value", "second_value"])
        self.assertEqual(outcomes, [[False, False]] * 4)
        engine = create_async_engine(DATABASE_URL,
            connect_args={"server_settings": {"search_path": self.schema}})
        async with engine.connect() as connection:
            after = list(await connection.execute(text(
                "SELECT first_value::text, second_value::text FROM startup_columns ORDER BY id")))
        await engine.dispose()
        self.assertEqual(after, before)

    async def test_full_migration_creates_a_new_schema(self):
        def migrate():
            engine = create_async_engine(DATABASE_URL,
                connect_args={"server_settings": {"search_path": self.schema}})
            previous = dbengine.get()
            dbengine.set(engine)
            try:
                app.Initializer.migrate_database(None, None)
            finally:
                asyncio.run(engine.dispose())
                dbengine.set(previous)

        await asyncio.to_thread(migrate)
        engine = create_async_engine(DATABASE_URL,
            connect_args={"server_settings": {"search_path": self.schema}})
        async with engine.connect() as connection:
            tables = set((await connection.execute(text(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = current_schema()"))).scalars())
        await engine.dispose()
        self.assertTrue({model.__table__.name for model in app.models.__dict__.values()
            if hasattr(model, "__table__")} <= tables)


if __name__ == "__main__":
    unittest.main()
