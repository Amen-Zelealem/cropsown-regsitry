"""Full (unmasked) register exports: who asked and why, kept in cropsown_full_export_log.

The worker writes full values only for an export that has a row here.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime

from openg2p_fastapi_common.models import BaseORMModel
from openg2p_registry_core.models import G2PRegisterExportDataQueue
from sqlalchemy import DateTime, String, Text, event, insert
from sqlalchemy.orm import Mapped, mapped_column

PERMISSION = "register:export_full"
_reason: ContextVar[str | None] = ContextVar("cropsown_full_export_reason", default=None)


class FullExportLog(BaseORMModel):
    __tablename__ = "cropsown_full_export_log"

    export_id: Mapped[str] = mapped_column(String, primary_key=True)
    register_id: Mapped[str] = mapped_column(String, nullable=False)
    requested_by: Mapped[str] = mapped_column(String, nullable=False, index=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)


@contextmanager
def full_export(reason: str):
    """An export queued inside this block is a full one, logged with the reason."""
    if not (reason or "").strip():
        raise ValueError("A full export needs a reason")
    token = _reason.set(reason.strip())
    try:
        yield
    finally:
        _reason.reset(token)


# In the transaction of the queue row: neither is saved without the other.
@event.listens_for(G2PRegisterExportDataQueue, "after_insert")
def _log_full_export(_mapper, connection, export):
    reason = _reason.get()
    if reason:
        connection.execute(insert(FullExportLog).values(
            export_id=export.export_id, register_id=export.register_id, requested_by=export.requested_by,
            requested_at=export.queued_at, reason=reason))


def is_full_export(session, export_id: str) -> bool:
    return session.get(FullExportLog, export_id) is not None
