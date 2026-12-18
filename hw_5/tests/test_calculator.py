from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from broker import EXCHANGE, QUEUES
from consumer import OPERATIONS, calculate, handle
from producer import EXAMPLES, publish


@pytest.mark.parametrize(
    ("op", "result"),
    [("add", 10), ("sub", 4), ("mul", 21), ("div", 7 / 3)],
)
def test_operations(op, result):
    assert calculate(op, b'{"a":7,"b":3}') == result


@pytest.mark.parametrize(
    ("op", "body"),
    [
        ("mod", b'{"a":5,"b":2}'),
        ("div", b'{"a":1,"b":0}'),
        ("add", b'{"a":'),
        ("mul", b"[]"),
        ("add", b'{"a":5}'),
        ("sub", b'{"a":5,"b":false}'),
        ("div", b'{"a":1,"b":2,"c":3}'),
        ("mul", b'{"a":1000000001,"b":2}'),
        ("add", b"\xff"),
    ],
)
def test_reject_invalid_work_without_requeue(op, body):
    channel = Mock()
    method = SimpleNamespace(routing_key=op, delivery_tag=10)
    handle(channel, method, SimpleNamespace(message_id="bad"), body)
    channel.basic_reject.assert_called_once_with(delivery_tag=10, requeue=False)
    channel.basic_ack.assert_not_called()


def test_log_and_ack(capsys):
    channel = Mock()
    method = SimpleNamespace(routing_key="mul", delivery_tag=12)
    handle(channel, method, SimpleNamespace(message_id="test"), b'{"a":-3,"b":8}')
    assert "ok id=test op=mul result=-24" in capsys.readouterr().out
    channel.basic_ack.assert_called_once_with(delivery_tag=12)
    channel.basic_reject.assert_not_called()


def test_example_routes_and_properties():
    assert {op for op, _ in EXAMPLES} == QUEUES.keys() == OPERATIONS.keys()
    channel = Mock()
    for op, body in EXAMPLES:
        publish(channel, op, body)
        args = channel.basic_publish.call_args.kwargs
        assert args["exchange"] == EXCHANGE
        assert args["routing_key"] == op
        assert args["body"] == body
        assert args["properties"].delivery_mode == 2
        assert args["properties"].message_id
        assert args["mandatory"]
