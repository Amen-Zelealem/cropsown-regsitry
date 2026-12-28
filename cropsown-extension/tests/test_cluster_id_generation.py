"""A cluster row saved without a Cluster ID gets CLTR/<year>/<5 digits>, numbered across the
Cluster information and Cultivation cluster tables; a row that has one keeps it."""
import uuid
from datetime import date, datetime

import pytest

pytest.importorskip("openg2p_registry_core")

from sqlalchemy import DateTime, create_engine, inspect  # noqa: E402
from sqlalchemy.dialects.postgresql import JSONB, UUID  # noqa: E402
from sqlalchemy.ext.compiler import compiles  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from openg2p_registry_cropsown_extension.register_domain.models import (  # noqa: E402
    G2PIntakeFormCluster,
    G2PIntakeFormCultivationCluster,
    G2PRegisterCluster,
    G2PRegisterCultivationCluster,
)
from openg2p_registry_cropsown_extension.register_domain.services import cluster_ids  # noqa: E402

MODELS = (G2PIntakeFormCluster, G2PRegisterCluster, G2PIntakeFormCultivationCluster, G2PRegisterCultivationCluster)
PREFIX = f"CLTR/{date.today().year}/"


@compiles(UUID, "sqlite")
def _uuid_on_sqlite(element, compiler, **kw):
    return "CHAR(36)"


@compiles(JSONB, "sqlite")
def _jsonb_on_sqlite(element, compiler, **kw):
    return "JSON"


def row(model, **values):
    data = {}
    for column in inspect(model).columns:
        if not column.nullable and column.default is None and column.server_default is None:
            if isinstance(column.type, UUID):
                data[column.key] = uuid.uuid4()
            elif isinstance(column.type, DateTime):
                data[column.key] = datetime.now()
            else:
                data[column.key] = str(uuid.uuid4()) if column.key.endswith("_id") else "x"
    data.update(values)
    return model(**{k: v for k, v in data.items() if k in inspect(model).columns})


@pytest.fixture()
def session():
    engine = create_engine("sqlite://")
    tables = [model.__table__ for model in MODELS]
    for table in tables:
        table.create(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_rows_without_an_id_are_numbered_across_both_kinds_and_in_one_flush(session):
    session.add_all([row(G2PIntakeFormCluster), row(G2PIntakeFormCluster)])
    session.flush()
    session.add(row(G2PIntakeFormCultivationCluster, cluster_id=""))
    session.commit()
    ids = sorted(r.cluster_id for model in MODELS for r in session.query(model))
    assert ids == [f"{PREFIX}00001", f"{PREFIX}00002", f"{PREFIX}00003"]


def test_an_id_given_is_kept_and_the_next_follows_the_highest(session):
    session.add(row(G2PRegisterCluster, cluster_id=f"{PREFIX}00041"))
    session.add(row(G2PRegisterCultivationCluster, cluster_id="IFARM-7"))
    session.commit()
    new = row(G2PIntakeFormCluster)
    session.add(new)
    session.commit()
    assert new.cluster_id == f"{PREFIX}00042"
    assert {r.cluster_id for r in session.query(G2PRegisterCultivationCluster)} == {"IFARM-7"}


def test_an_update_fills_a_missing_id_and_never_replaces_one(session):
    legacy = row(G2PIntakeFormCluster, cluster_name="old")
    session.add(legacy)
    session.commit()
    session.execute(G2PIntakeFormCluster.__table__.update().values(cluster_id=None))  # saved before IDs
    session.commit()
    session.refresh(legacy)
    legacy.cluster_name = "renamed"
    session.commit()
    first = legacy.cluster_id
    assert first.startswith(PREFIX)
    legacy.cluster_id = None  # a save that blanks the read-only field
    legacy.cluster_name = "again"
    session.commit()
    assert legacy.cluster_id == first


def test_a_cultivation_cluster_keeps_the_id_of_its_plan_and_follows_another(session):
    session.add(row(G2PRegisterCluster, cluster_id=f"{PREFIX}00007"))
    session.add(row(G2PRegisterCluster, cluster_id=f"{PREFIX}00008"))
    session.commit()
    planned = row(G2PIntakeFormCultivationCluster, cluster_id=f"{PREFIX}00007")
    typed = row(G2PIntakeFormCultivationCluster, cluster_id=None)
    session.add_all([planned, typed])
    session.commit()
    assert (planned.cluster_id, typed.cluster_id) == (f"{PREFIX}00007", f"{PREFIX}00009")
    planned.cluster_id = f"{PREFIX}00008"  # another plan was chosen
    session.commit()
    assert planned.cluster_id == f"{PREFIX}00008"


def saved_again(session, record, **values):
    """Save a stored row again with these values, loaded first as the server loads it."""
    session.refresh(record)
    for key, value in values.items():
        setattr(record, key, value)
    session.commit()
    return record.cluster_id


@pytest.mark.parametrize("plan_table", [G2PRegisterCluster, G2PIntakeFormCluster])
@pytest.mark.parametrize("table", [G2PIntakeFormCultivationCluster, G2PRegisterCultivationCluster])
@pytest.mark.parametrize("blank", [None, ""])
def test_a_cultivation_cluster_that_leaves_its_plan_gets_a_new_id(session, plan_table, table, blank):
    session.add(row(plan_table, cluster_id=f"{PREFIX}00007"))
    record = row(table, cluster_id=f"{PREFIX}00007")
    session.add(record)
    session.commit()
    assert saved_again(session, record, cluster_id=blank) == f"{PREFIX}00008"
    assert saved_again(session, record, cluster_id=blank) == f"{PREFIX}00008"  # now its own


def test_a_cultivation_cluster_with_its_plan_or_its_own_id_keeps_it(session):
    session.add(row(G2PRegisterCluster, cluster_id=f"{PREFIX}00007"))
    planned = row(G2PIntakeFormCultivationCluster, cluster_id=f"{PREFIX}00007")
    own = row(G2PIntakeFormCultivationCluster, cluster_id=f"{PREFIX}00020")
    session.add_all([planned, own])
    session.commit()
    assert saved_again(session, planned, cluster_name="Other name") == f"{PREFIX}00007"
    assert saved_again(session, planned, cluster_id=f"{PREFIX}00007") == f"{PREFIX}00007"
    assert saved_again(session, own, cluster_id=None) == f"{PREFIX}00020"


def test_a_planning_cluster_that_is_blanked_keeps_its_id(session):
    plan = row(G2PRegisterCluster, cluster_id=f"{PREFIX}00007")
    session.add_all([plan, row(G2PIntakeFormCultivationCluster, cluster_id=f"{PREFIX}00007")])
    session.commit()
    assert saved_again(session, plan, cluster_id=None) == f"{PREFIX}00007"


def test_all_four_cluster_tables_take_part():
    assert {t.name for t in cluster_ids._TABLES} == {m.__tablename__ for m in MODELS}
