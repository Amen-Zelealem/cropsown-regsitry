"""The Kafka consumer passes on only the messages accept_when takes."""

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from openg2p_registry_connector_extension import kafka_accept  # noqa: E402

IFARM = ("(share_id == 'planning' && moment == 'planned') || "
         "(share_id != 'planning' && moment == 'completed')")


class Connector:
    connector_id = "ifarm"

    def __init__(self, **config):
        self._config = config

    def get_source_config(self):
        return self._config


def consumer_class(messages, committed):
    class Consumer:
        async def iter_messages(self, connector):
            for n, data in enumerate(messages):
                yield SimpleNamespace(source_event_id=f"e{n}", data=data)
                committed.append(f"e{n}")

    kafka_accept.install(Consumer)
    return Consumer


def taken(connector, messages):
    committed = []

    async def read():
        return [r.source_event_id async for r in consumer_class(messages, committed)().iter_messages(connector)]

    return asyncio.run(read()), committed


MESSAGES = [
    {"share_id": "sowing", "moment": "planned"},
    {"share_id": "sowing", "moment": "started"},
    {"share_id": "sowing", "moment": "completed"},
    {"share_id": "planning", "moment": "planned"},
    {"share_id": "planning", "moment": "completed"},
    {"share_id": "harvesting", "moment": "deleted"},
]


def test_only_finished_ifarm_activities_are_taken_and_every_offset_is_committed():
    result, committed = taken(Connector(accept_when=IFARM), MESSAGES)
    assert result == ["e2", "e3"]
    assert committed == [f"e{n}" for n in range(len(MESSAGES))]


def test_without_accept_when_every_message_is_taken():
    result, _ = taken(Connector(), MESSAGES)
    assert result == [f"e{n}" for n in range(len(MESSAGES))]


def test_a_message_without_the_fields_is_skipped():
    result, _ = taken(Connector(accept_when=IFARM), [{"_raw": "text"}, {}])
    assert result == []


def test_an_invalid_expression_names_the_connector():
    with pytest.raises(ValueError, match="ifarm: accept_when is not a JMESPath expression"):
        taken(Connector(accept_when="moment =="), MESSAGES)


def test_installing_twice_wraps_once_and_keeps_the_other_wrappers_marks():
    class Consumer:
        async def iter_messages(self, connector):
            yield None

    Consumer.iter_messages._openg2p_registry_connector_extension_kafka_ssl = True
    kafka_accept.install(Consumer)
    first = Consumer.iter_messages
    kafka_accept.install(Consumer)
    assert Consumer.iter_messages is first
    assert first._openg2p_registry_connector_extension_kafka_ssl
    assert first._openg2p_registry_connector_extension_kafka_accept
