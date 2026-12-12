"""TLS for the connector's Kafka consumer.

The published ``kafka_consumer`` transport passes the SASL settings from the connector's auth
secrets but never an ``ssl_context``, and aiokafka refuses SSL and SASL_SSL without one, so such a
connector cannot start. While a kafka_consumer connector builds its consumer, this supplies the
context: it verifies the broker against ``ssl_ca_pem`` in the connector's auth secrets (a broker
with its own CA, such as iFarm's) or, without it, against the system CAs. Hostnames are checked.
"""

import contextlib
import contextvars
import logging

_logger = logging.getLogger("connector.extension.kafka_ssl")
_MARK = "_openg2p_registry_connector_extension_kafka_ssl"
SSL_PROTOCOLS = ("SSL", "SASL_SSL")
CA_SECRET = "ssl_ca_pem"

_connector = contextvars.ContextVar("kafka_ssl_connector", default=None)


def ssl_context_for(connector):
    from aiokafka.helpers import create_ssl_context

    ca_pem = connector.get_auth_secrets().get(CA_SECRET)
    _logger.info("Kafka TLS for connector %s verifies against %s",
                 getattr(connector, "connector_id", "?"), CA_SECRET if ca_pem else "the system CAs")
    return create_ssl_context(cadata=ca_pem) if ca_pem else create_ssl_context()


def _install_consumer_class() -> None:
    import aiokafka

    base = aiokafka.AIOKafkaConsumer
    if getattr(base, _MARK, False):
        return

    class AIOKafkaConsumer(base):
        def __init__(self, *topics, **kwargs):
            connector = _connector.get()
            if (connector is not None and kwargs.get("ssl_context") is None
                    and kwargs.get("security_protocol") in SSL_PROTOCOLS):
                kwargs["ssl_context"] = ssl_context_for(connector)
            super().__init__(*topics, **kwargs)

    setattr(AIOKafkaConsumer, _MARK, True)
    aiokafka.AIOKafkaConsumer = AIOKafkaConsumer


def install(KafkaEventConsumer) -> None:
    iter_messages = KafkaEventConsumer.iter_messages
    if getattr(iter_messages, _MARK, False):
        return
    _install_consumer_class()

    async def wrapped(self, connector):
        token = _connector.set(connector)
        try:
            async with contextlib.aclosing(iter_messages(self, connector)) as records:
                async for record in records:
                    yield record
        finally:
            with contextlib.suppress(ValueError):  # closed from another context
                _connector.reset(token)

    setattr(wrapped, _MARK, True)
    KafkaEventConsumer.iter_messages = wrapped
