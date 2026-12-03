from datetime import UTC, datetime, timedelta

from avonitor_core.domains.alerts.rules import OFFLINE_GRACE
from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.farms.service import FarmService
from avonitor_ingestor.alerting import raise_alerts
from avonitor_ingestor.handler import MessageHandler

NOW = datetime(2026, 11, 21, 14, 0, tzinfo=UTC)
STATUS = "avonitor/v1/finca-uts/nodo-01/status"


def test_the_last_will_of_a_node_becomes_one_alert(session_factory):
    handler = MessageHandler(session_factory)
    handler.handle(STATUS, b'{"schema": "node-status.v1", "online": false}', NOW)
    # Una reconexión de segundos no avisa: se espera `OFFLINE_GRACE`.
    assert raise_alerts(session_factory, NOW + timedelta(seconds=3)) == 0
    assert raise_alerts(session_factory, NOW + OFFLINE_GRACE) == 1
    # La siguiente vuelta no la repite.
    assert raise_alerts(session_factory, NOW + OFFLINE_GRACE + timedelta(seconds=3)) == 0
    with session_factory() as session:
        [alert] = AlertService(session).list_alerts(FarmService(session).list_farms())
    assert (alert.title, alert.severity) == ("Nodo 1 se desconectó", "critical")


def test_an_online_node_raises_nothing(session_factory):
    handler = MessageHandler(session_factory)
    handler.handle(STATUS, b'{"schema": "node-status.v1", "online": true}', NOW)
    assert raise_alerts(session_factory, NOW) == 0
