import pytest

from avonitor_ingestor.topics import IRRIGATION_ACK, SUBSCRIPTIONS, command_topic, parse


def test_parse_valid_topic():
    assert parse("avonitor/v1/finca-uts/nodo-01/telemetry") == ("finca-uts", "nodo-01", "telemetry")


def test_parse_rejects_foreign_topic():
    with pytest.raises(ValueError):
        parse("otro/v1/x/y/telemetry")


def test_subscribes_to_irrigation_acks():
    assert IRRIGATION_ACK in SUBSCRIPTIONS
    assert parse("avonitor/v1/finca-uts/nodo-01/cmd/irrigation/ack") == (
        "finca-uts",
        "nodo-01",
        "cmd/irrigation/ack",
    )


def test_command_topic_for_node():
    assert command_topic("finca-uts", "nodo-01") == "avonitor/v1/finca-uts/nodo-01/cmd/irrigation"


@pytest.mark.parametrize(
    ("farm_id", "node_id"),
    [
        ("finca-uts", "+"),
        ("finca-uts", "nodo/01"),
        ("#", "nodo-01"),
        ("Finca-UTS", "nodo-01"),
        ("", "nodo-01"),
        ("finca-uts", "n1"),
        ("finca-uts", "n" * 41),
        ("finca--uts", "nodo-01"),
    ],
)
def test_command_topic_rejects_ids_outside_contract(farm_id, node_id):
    with pytest.raises(ValueError):
        command_topic(farm_id, node_id)


def test_command_topic_accepts_the_longest_contract_id():
    node_id = "n" * 40
    assert command_topic("finca-uts", node_id) == f"avonitor/v1/finca-uts/{node_id}/cmd/irrigation"
