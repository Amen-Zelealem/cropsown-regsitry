"""The Kafka consumer gets an SSL context for SSL and SASL_SSL brokers."""

import asyncio
import datetime
import ssl
import sys
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from openg2p_registry_connector_extension import startup  # noqa: E402

startup.register()
import aiokafka  # noqa: E402
from aiokafka.consumer import AIOKafkaConsumer as PublishedConsumer  # noqa: E402
from openg2p_connector_service.transports.events.kafka_consumer import KafkaEventConsumer  # noqa: E402


def _ca_pem(name="ifarm-test-ca"):
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .sign(key, hashes.SHA256()))
    return cert.public_bytes(serialization.Encoding.PEM).decode()


class Connector:
    connector_id = "ifarm-test"
    transport_type = "kafka_consumer"

    def __init__(self, **secrets):
        self._secrets = secrets

    def get_source_config(self):
        return {"bootstrap_servers": "broker.invalid:9094", "topic": "t", "consumer_group": "g"}

    def get_auth_secrets(self):
        return self._secrets


class Stop(Exception):
    pass


@pytest.fixture
def started(monkeypatch):
    """The consumer the transport builds, stopped at start() before any connection."""
    seen = {}

    async def start(self):
        seen["consumer"] = self
        raise Stop

    monkeypatch.setattr(PublishedConsumer, "start", start)
    monkeypatch.setattr(PublishedConsumer, "stop", lambda self: asyncio.sleep(0))

    def run(connector):
        async def consume():
            async for _ in KafkaEventConsumer().iter_messages(connector):
                pass

        with pytest.raises(Stop):
            asyncio.run(consume())
        return seen["consumer"]._client._ssl_context

    return run


SASL = {"sasl_mechanism": "SCRAM-SHA-512", "username": "u", "password": "p"}


def test_hook_wraps_the_published_kafka_consumer():
    assert getattr(KafkaEventConsumer.iter_messages, "_openg2p_registry_connector_extension_kafka_ssl", False)
    assert getattr(aiokafka.AIOKafkaConsumer, "_openg2p_registry_connector_extension_kafka_ssl", False)


def test_sasl_ssl_verifies_against_the_ca_in_the_auth_secrets(started):
    ctx = started(Connector(security_protocol="SASL_SSL", ssl_ca_pem=_ca_pem(), **SASL))
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname
    issuers = [dict(i[0] for i in c["subject"]).get("commonName") for c in ctx.get_ca_certs()]
    assert issuers == ["ifarm-test-ca"]


def test_sasl_ssl_without_a_ca_uses_the_system_cas(started):
    ctx = started(Connector(security_protocol="SASL_SSL", **SASL))
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname


def test_sasl_plaintext_gets_no_ssl_context(started):
    assert started(Connector(security_protocol="SASL_PLAINTEXT", **SASL)) is None


def test_aiokafka_used_outside_the_transport_is_unchanged():
    async def build():
        return aiokafka.AIOKafkaConsumer("t", bootstrap_servers="broker.invalid:9092", security_protocol="SASL_SSL",
                                        sasl_mechanism="PLAIN", sasl_plain_username="u", sasl_plain_password="p")

    with pytest.raises(ValueError, match="ssl_context"):
        asyncio.run(build())


def test_install_is_idempotent():
    from openg2p_registry_connector_extension import kafka_ssl

    wrapped, cls = KafkaEventConsumer.iter_messages, aiokafka.AIOKafkaConsumer
    kafka_ssl.install(KafkaEventConsumer)
    assert KafkaEventConsumer.iter_messages is wrapped and aiokafka.AIOKafkaConsumer is cls
