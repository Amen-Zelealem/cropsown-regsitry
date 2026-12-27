"""Cluster IDs for Cluster information and Cultivation cluster rows.

A cluster row saved without a Cluster ID gets the next one, CLTR/<year>/<5 digits>,
when it is written (insert, or an update of a row that still has none; an update
that blanks it keeps the ID the row had). The Add cluster dialog shows Cluster ID
read-only; it is filled once the row is saved.
A row that already carries an ID (iFarm, an import, an earlier save) keeps it.

The number is the highest CLTR/<year>/ number found in the four cluster tables
(intake and register, both kinds) plus one, so an approved row keeps the number
its intake row was given and the two kinds never share one. On PostgreSQL a
transaction-scoped advisory lock serialises concurrent saves; rows written in
the same flush are numbered from a per-connection counter.
"""

from datetime import date

from sqlalchemy import event, inspect, select, text

PREFIX = "CLTR"
_LOCK_SQL = text("SELECT pg_advisory_xact_lock(hashtext('cropsown-cluster-id'))")
_TABLES = []


def _prefix(today: date | None = None) -> str:
    return f"{PREFIX}/{(today or date.today()).year}/"


def next_cluster_id(connection, today: date | None = None) -> str:
    prefix = _prefix(today)
    if connection.dialect.name == "postgresql":
        connection.execute(_LOCK_SQL)
    highest = connection.info.get(("cropsown_cluster_id", prefix), 0)
    for table in _TABLES:
        rows = connection.execute(select(table.c.cluster_id).where(table.c.cluster_id.like(f"{prefix}%")))
        for (value,) in rows:
            tail = (value or "")[len(prefix):]
            if tail.isdigit():
                highest = max(highest, int(tail))
    connection.info[("cropsown_cluster_id", prefix)] = highest + 1
    return f"{prefix}{highest + 1:05d}"


def _assign(mapper, connection, target):
    if str(getattr(target, "cluster_id", None) or "").strip():
        return
    # A save that blanks the read-only Cluster ID keeps the one the row had.
    earlier = [v for v in inspect(target).attrs.cluster_id.history.deleted if str(v or "").strip()]
    # The ID of a cluster plan leaves the Cultivation row together with the plan.
    plans = [t for t in _TABLES if "cultivation" not in t.name] if "cultivation" in mapper.local_table.name else []
    if earlier and any(connection.execute(select(t.c.cluster_id).where(t.c.cluster_id == earlier[0])).first() for t in plans):
        earlier = []
    target.cluster_id = earlier[0] if earlier else next_cluster_id(connection)


def register_cluster_id_generation(*model_classes) -> None:
    """Number the cluster rows of these models; their tables are searched for the next number."""
    for model in model_classes:
        if model.__table__ not in _TABLES:
            _TABLES.append(model.__table__)
        if not event.contains(model, "before_insert", _assign):
            event.listen(model, "before_insert", _assign)
            event.listen(model, "before_update", _assign)
