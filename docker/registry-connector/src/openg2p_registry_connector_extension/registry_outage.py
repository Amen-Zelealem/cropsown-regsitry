"""Wait for the registry instead of dead-lettering while it cannot be reached.

The published pipeline dead-letters a record whose delivery fails, and a Kafka consumer commits the
offset anyway, so an outage of the registry leaves every message of that time for an operator to
replay. With ``hold_while_registry_unreachable`` in its ``source_config``, a connector raises
``RegistryUnreachable`` instead when the registry could not be reached (no connection, a timeout,
or HTTP 429, 502, 503 or 504). The consumer loop then rolls back the run, does not commit the
offset, and restarts after its backoff (up to a minute), so the same message is delivered again
until the registry answers. A refusal by the registry, or any other HTTP status, is dead-lettered as
before, so one bad message cannot stop the ones behind it.
"""

import contextvars
import functools

import httpx

_MARK = "_openg2p_registry_connector_extension_registry_outage"
HOLD = "hold_while_registry_unreachable"
STATUSES = (429, 502, 503, 504)

_unreachable = contextvars.ContextVar("registry_unreachable", default=None)


class RegistryUnreachable(RuntimeError):
    pass


def holds(connector) -> bool:
    return str((connector.get_source_config() or {}).get(HOLD, "")).lower() in ("true", "1", "yes", "on")


def unreachable(exc: Exception) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in STATUSES
    return isinstance(exc, httpx.TransportError)


def _install_client(PartnerIngestClient) -> None:
    send = PartnerIngestClient.send
    if getattr(send, _MARK, False):
        return

    @functools.wraps(send)
    async def wrapped(self, *args, **kwargs):
        try:
            return await send(self, *args, **kwargs)
        except Exception as exc:
            seen = _unreachable.get()
            if seen is not None and unreachable(exc):
                seen.append(exc)
            raise

    setattr(wrapped, _MARK, True)
    PartnerIngestClient.send = wrapped


def install(IngestionService, PartnerIngestClient=None) -> None:
    if PartnerIngestClient is None:
        from openg2p_connector_service.clients.partner_ingest_client import PartnerIngestClient
    process_record = IngestionService.process_record
    if getattr(process_record, _MARK, False):
        return
    _install_client(PartnerIngestClient)

    @functools.wraps(process_record)
    async def wrapped(self, connector, *args, **kwargs):
        if not holds(connector):
            return await process_record(self, connector, *args, **kwargs)
        seen = []
        token = _unreachable.set(seen)
        try:
            run = await process_record(self, connector, *args, **kwargs)
        finally:
            _unreachable.reset(token)
        if seen and getattr(run.status, "value", run.status) == "FAILED":
            raise RegistryUnreachable(f"The registry cannot be reached ({type(seen[-1]).__name__}: {seen[-1]})")
        return run

    setattr(wrapped, _MARK, True)
    IngestionService.process_record = wrapped
