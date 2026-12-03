"""Conexión con el broker: con TLS, el certificado siempre se verifica."""

import ssl

from avonitor_ingestor.config import IngestorSettings


def test_without_tls_there_is_no_context():
    assert IngestorSettings(mqtt_tls=False).tls_context() is None


def test_tls_verifies_the_certificate_and_the_broker_name():
    context = IngestorSettings(mqtt_tls=True).tls_context()
    assert context is not None
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True


def test_tls_is_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("MQTT_TLS", "true")
    assert IngestorSettings().mqtt_tls is True
