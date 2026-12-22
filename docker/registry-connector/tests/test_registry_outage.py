"""A connector waits for an unreachable registry instead of dead-lettering."""

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from openg2p_registry_connector_extension import registry_outage  # noqa: E402


def status_error(code):
    request = httpx.Request("POST", "http://partner-api/partner/ingest_data")
    return httpx.HTTPStatusError("failed", request=request, response=httpx.Response(code, request=request))


class Connector:
    connector_id = "ifarm"

    def __init__(self, **config):
        self._config = config

    def get_source_config(self):
        return self._config


def classes(error):
    class Client:
        async def send(self, payload, **kwargs):
            if error is not None:
                raise error
            return "corr-1"

    class Service:
        def __init__(self):
            self._client = Client()

        async def process_record(self, connector, source_event_id, raw_data, session):
            try:
                await self._client.send({})
            except Exception as exc:
                return SimpleNamespace(status=SimpleNamespace(value="FAILED"), last_error=str(exc))
            return SimpleNamespace(status=SimpleNamespace(value="SUCCESS"), last_error=None)

    registry_outage.install(Service, Client)
    return Service


def process(connector, error):
    return asyncio.run(classes(error)().process_record(connector, "e1", {}, None))


HOLD = Connector(hold_while_registry_unreachable=True)


@pytest.mark.parametrize("error", [
    httpx.ConnectError("refused"), httpx.ReadTimeout("slow"),
    status_error(429), status_error(502), status_error(503), status_error(504)])
def test_an_unreachable_registry_stops_the_record(error):
    with pytest.raises(registry_outage.RegistryUnreachable, match="cannot be reached"):
        process(HOLD, error)


@pytest.mark.parametrize("error", [status_error(400), status_error(500), ValueError("Partner API rejected payload")])
def test_a_refusal_or_server_error_is_dead_lettered_as_before(error):
    assert process(HOLD, error).status.value == "FAILED"


def test_without_the_setting_an_outage_is_dead_lettered_as_before():
    assert process(Connector(), httpx.ConnectError("refused")).status.value == "FAILED"


def test_a_delivered_record_is_returned():
    assert process(HOLD, None).status.value == "SUCCESS"


def test_an_unreachable_error_outside_a_held_record_is_not_remembered():
    service = classes(httpx.ConnectError("refused"))()
    with pytest.raises(httpx.ConnectError):
        asyncio.run(service._client.send({}))
    assert process(Connector(), httpx.ConnectError("refused")).status.value == "FAILED"


def test_installing_twice_wraps_once():
    Service = classes(None)
    first = Service.process_record
    registry_outage.install(Service, type(Service()._client))
    assert Service.process_record is first
