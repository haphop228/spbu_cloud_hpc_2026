"""Send a reproducible cycle of four calculations and two bad messages."""

import argparse
from itertools import cycle
from uuid import uuid4

import pika

from broker import EXCHANGE, connect, declare

EXAMPLES = (
    ("add", b'{"a": 8, "b": 4}'),
    ("sub", b'{"a": 8, "b": 4}'),
    ("mul", b'{"a": 8, "b": 4}'),
    ("div", b'{"a": 8, "b": 4}'),
    ("div", b'{"a": 8, "b": 0}'),
    ("add", b'{"a":'),
)


def publish(channel, operation, body):
    message_id = uuid4().hex
    channel.basic_publish(
        exchange=EXCHANGE,
        routing_key=operation,
        body=body,
        properties=pika.BasicProperties(
            message_id=message_id, content_type="application/json", delivery_mode=2
        ),
        mandatory=True,
    )
    print(f"sent id={message_id} op={operation} body={body.decode()}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="send one batch and exit")
    args = parser.parse_args()
    with connect() as connection:
        channel = connection.channel()
        declare(channel)
        channel.confirm_delivery()
        messages = EXAMPLES if args.once else cycle(EXAMPLES)
        for operation, body in messages:
            publish(channel, operation, body)
            if not args.once:
                connection.sleep(3)


if __name__ == "__main__":
    main()
