"""Only the Kafka messages a connector takes.

The published ``kafka_consumer`` transport forwards every message on its topic. A source such as
iFarm publishes each activity several times (planned, started, completed), and the registry should
get only one of them. ``accept_when`` in the connector's ``source_config`` is a JMESPath expression
over the message; a message it does not make true is skipped: never sent, never dead-lettered, and
its offset is committed like any other. Without ``accept_when`` every message is taken.
"""

import contextlib
import functools
import logging

import jmespath

_logger = logging.getLogger("connector.extension.kafka_accept")
_MARK = "_openg2p_registry_connector_extension_kafka_accept"
ACCEPT = "accept_when"


def acceptor(connector):
    expression = (connector.get_source_config() or {}).get(ACCEPT)
    if not expression:
        return None
    try:
        compiled = jmespath.compile(expression)
    except jmespath.exceptions.JMESPathError as exc:
        raise ValueError(f"Connector {connector.connector_id}: {ACCEPT} is not a JMESPath expression: {exc}") from None
    return lambda data: bool(compiled.search(data))


def install(KafkaEventConsumer) -> None:
    iter_messages = KafkaEventConsumer.iter_messages
    if getattr(iter_messages, _MARK, False):
        return

    @functools.wraps(iter_messages)
    async def wrapped(self, connector):
        accepts = acceptor(connector)
        async with contextlib.aclosing(iter_messages(self, connector)) as records:
            async for record in records:
                if accepts is None or accepts(record.data):
                    yield record
                else:
                    _logger.info("Connector %s skipped %s: %s is false",
                                 connector.connector_id, record.source_event_id, ACCEPT)

    setattr(wrapped, _MARK, True)
    KafkaEventConsumer.iter_messages = wrapped
