"""A crop record entered with only a Farmer ID takes the FAN of that farmer, so a search by FAN finds it."""
import importlib
import os

import pytest

pytest.importorskip("openg2p_registry_core")
from native_db_fixture import NativeDbFixture  # noqa: E402

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_cropsown_extension")
models = importlib.import_module(PACKAGE + ".register_domain.models")
intake = importlib.import_module(PACKAGE + ".register_domain.services.crop_intake_service")

FARMER, FAN = "FR-0000000001", "1234" * 4


class CropRecordFanDatabaseTests(NativeDbFixture):
    async def farmer(self, session, farmer_id=FARMER, fan=FAN):
        await self.add(session, models.G2PRegisterFarmer, functional_record_id=farmer_id, fayda_fan_id=fan,
                       farmer_name="Test Farmer", record_status="ACTIVE")

    async def add(self, session, model, **values):
        for column in model.__table__.columns:
            if column.name not in values and not column.nullable and column.default is None:
                kind = column.type.python_type
                values[column.name] = {str: os.urandom(8).hex(), int: 0, float: 0.0, bool: False}.get(
                    kind, "2026-01-01")
                if column.type.__class__.__name__ == "DateTime":
                    values[column.name] = importlib.import_module("datetime").datetime(2026, 1, 1)
        row = model(**values)
        session.add(row)
        await session.flush()
        return row

    async def test_an_intake_with_only_the_farmer_id_takes_the_fan_and_name_of_the_farmer(self):
        async with self.sessions() as session:
            await self.farmer(session)
            row = models.G2PIntakeFormCropSown(farmer_id=FARMER)
            await intake.CropIntakeService._fill_farmer_name(row, session)
            self.assertEqual((row.fayda_fan_id, row.farmer_name), (FAN, "Test Farmer"))

    async def test_a_name_already_entered_stays_and_the_fan_is_still_filled(self):
        async with self.sessions() as session:
            await self.farmer(session)
            row = models.G2PIntakeFormCropSown(farmer_id=FARMER, farmer_name="As Entered")
            await intake.CropIntakeService._fill_farmer_name(row, session)
            self.assertEqual((row.fayda_fan_id, row.farmer_name), (FAN, "As Entered"))
