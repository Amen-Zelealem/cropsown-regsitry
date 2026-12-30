# ruff: noqa: E402
"""Domain initialization using the upstream Farmer 1.2 extension pattern."""
import asyncio
import logging
from .config import Settings
_config = Settings.get_config()
from openg2p_fastapi_common.app import Initializer as BaseInitializer
from openg2p_fastapi_common.context import dbengine
from openg2p_registry_core.app import Initializer as CoreInitializer
from sqlalchemy import text
from sqlalchemy.dialects import postgresql
from .register_domain import models, services

MODEL_NAMES = ['G2PRegisterFarmer', 'G2PRegisterHistoryFarmer', 'G2PIntakeFormFarmer', 'G2PRegisterCropSown', 'G2PRegisterHistoryCropSown', 'G2PIntakeFormCropSown', 'G2PRegisterPlanning', 'G2PRegisterHistoryPlanning', 'G2PIntakeFormPlanning', 'G2PRegisterCultivation', 'G2PRegisterHistoryCultivation', 'G2PIntakeFormCultivation', 'G2PRegisterSowing', 'G2PRegisterHistorySowing', 'G2PIntakeFormSowing', 'G2PRegisterProduction', 'G2PRegisterHistoryProduction', 'G2PIntakeFormProduction', 'G2PRegisterHarvest', 'G2PRegisterHistoryHarvest', 'G2PIntakeFormHarvest', 'G2PRegisterInfestation', 'G2PRegisterHistoryInfestation', 'G2PIntakeFormInfestation', 'G2PRegisterCluster', 'G2PRegisterHistoryCluster', 'G2PIntakeFormCluster', 'G2PRegisterCultivationCluster', 'G2PRegisterHistoryCultivationCluster', 'G2PIntakeFormCultivationCluster']
SERVICE_NAMES = ['G2PRegisterDomainServiceCluster', 'G2PRegisterDomainServiceCropSown', 'G2PRegisterDomainServiceCultivation', 'G2PRegisterDomainServiceCultivationCluster', 'G2PRegisterDomainServiceFarmer', 'G2PRegisterDomainServiceHarvest', 'G2PRegisterDomainServiceInfestation', 'G2PRegisterDomainServicePlanning', 'G2PRegisterDomainServiceProduction', 'G2PRegisterDomainServiceSowing']


_logger = logging.getLogger(_config.logging_default_logger_name)


async def add_missing_columns(model) -> list[str]:
    """Add the model's columns that its existing table lacks; return their names.

    create_migrate() only creates a table that is not there yet, so a column added
    to a model later never reaches a database whose table already exists, and every
    query of that table then fails. Same approach as OpenG2P's farmer registry
    (add_missing_columns in its app.py, 1.4.2).

    Columns are added nullable unless they carry a server default, so existing rows
    stay valid. Nothing is ever changed or dropped: a column the model no longer
    declares keeps its data.
    """
    table = model.__table__
    dialect = postgresql.dialect()
    quote = dialect.identifier_preparer.quote_identifier
    async with dbengine.get().begin() as conn:
        existing = set((await conn.execute(text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = :name"), {"name": table.name})).scalars())
        if not existing:
            return []  # no table yet: create_migrate creates it whole
        added = []
        for column in table.columns:
            if column.name in existing:
                continue
            ddl = (f"ALTER TABLE {quote(table.name)} ADD COLUMN IF NOT EXISTS {quote(column.name)} "
                   + column.type.compile(dialect=dialect))
            default = column.server_default
            if default is not None:
                ddl += f" DEFAULT {getattr(default.arg, 'text', default.arg)}"
                if not column.nullable:
                    ddl += " NOT NULL"
            await conn.execute(text(ddl))
            added.append(column.name)
    if added:
        _logger.info("Added columns to %s: %s", table.name, added)
    return added


async def convert_text_to_list(model, column: str) -> bool:
    """Convert a column that became a multi-select from text to jsonb; True when it was converted.

    create_migrate() never alters an existing column, so a table made while the field
    held one code (or a comma-separated list) keeps text, and the API then writes a list
    to a text column. Every stored value becomes a list of codes; a blank becomes NULL.
    Idempotent: only a text column is touched. The transaction lock serializes both APIs.
    No reporting view reads these columns; a view that did would have to be dropped first.
    """
    table = model.__table__.name
    async with dbengine.get().begin() as conn:
        # Staff and partner startup share this conversion step.
        await conn.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
                           {"key": "cropsown.convert_text_to_list"})
        data_type = (await conn.execute(text(
            "SELECT data_type FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = :name AND column_name = :column"),
            {"name": table, "column": column})).scalar()
        if data_type not in ("character varying", "text"):
            return False
        await conn.execute(text(
            f'ALTER TABLE "{table}" ALTER COLUMN "{column}" TYPE jsonb USING CASE '
            f"""WHEN "{column}" IS NULL OR btrim("{column}") = '' THEN NULL """
            f"""WHEN left(btrim("{column}"), 1) = '[' THEN CAST("{column}" AS jsonb) """
            f"""ELSE to_jsonb(string_to_array(regexp_replace(btrim("{column}"), ' *, *', ',', 'g'), ',')) END"""))
    _logger.info("Converted %s.%s from text to a list of codes", table, column)
    return True


class Initializer(BaseInitializer):
    def initialize(self, **kwargs):
        super().initialize()
        CoreInitializer().initialize()
        for name in SERVICE_NAMES:
            getattr(services, name)()
        from .awe_proxy import install as install_scoped_awe_tasks
        install_scoped_awe_tasks()
        from .history_change_request_source import install as install_history_change_request_source
        install_history_change_request_source()
        from .history_without_change_request import install as install_history_without_change_request
        install_history_without_change_request()
        from .register_domain.services.attribute_messages import install_attribute_messages
        install_attribute_messages()
        from .register_domain.services.crop_intake_service import install as install_crop_intake
        install_crop_intake()
        from .pipeline_change_request import install_farmer_ingest, protect_approval_facts
        protect_approval_facts()
        install_farmer_ingest()
        from .personal_data_masking import install as install_list_masking
        install_list_masking()
        from .full_export_controller import install as install_full_export
        install_full_export()

    def migrate_database(self, args):
        async def migrate():
            for name in MODEL_NAMES:
                model = getattr(models, name)
                await model.create_migrate()
                await add_missing_columns(model)
            from .full_export import FullExportLog
            await FullExportLog.create_migrate()
            # Existing databases: these fields held text before they became multi-selects.
            for prefix in ("G2PRegister", "G2PRegisterHistory", "G2PIntakeForm"):
                await convert_text_to_list(getattr(models, prefix + "Cultivation"), "land_prep_method")
                await convert_text_to_list(getattr(models, prefix + "Infestation"), "disease_type")
        # OAN Farmer's migration-loop boundary: don't reuse connections from
        # the core migration's already-closed event loop.
        dbengine.get().sync_engine.dispose(close=False)
        asyncio.run(migrate())
