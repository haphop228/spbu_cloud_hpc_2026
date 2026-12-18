"""Inspect a disposable test broker after one example batch."""

from time import monotonic

from broker import DLQ, QUEUES, connect
from producer import EXAMPLES

with connect() as connection:
    channel = connection.channel()
    deadline = monotonic() + 15
    while channel.queue_declare(queue=DLQ, passive=True).method.message_count < 2:
        if monotonic() > deadline:
            raise TimeoutError("Expected two failed messages in the DLQ")
        connection.sleep(0.25)

    rejected = set()
    for _ in range(2):
        method, properties, body = channel.basic_get(queue=DLQ)
        death = properties.headers["x-death"][0]
        assert death["reason"] == "rejected", death
        assert death["queue"] == QUEUES[method.routing_key], death
        rejected.add((method.routing_key, body))
        channel.basic_ack(delivery_tag=method.delivery_tag)

    assert rejected == set(EXAMPLES[-2:]), rejected
    for queue in [*QUEUES.values(), DLQ]:
        assert (
            channel.queue_declare(queue=queue, passive=True).method.message_count == 0
        )
    print("OK: division by zero and malformed JSON reached the DLQ via RabbitMQ.")
