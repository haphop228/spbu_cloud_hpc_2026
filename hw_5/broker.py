"""Shared connection and routing for the calculator demo."""

import os

import pika

EXCHANGE = "calc.tasks"
DLX = "calc.dead"
DLQ = "calc.dlq"
QUEUES = {op: f"calc.{op}" for op in ("add", "sub", "mul", "div")}


def connect():
    credentials = pika.PlainCredentials(
        os.environ["RABBITMQ_USER"], os.environ["RABBITMQ_PASSWORD"]
    )
    params = pika.ConnectionParameters(
        host=os.environ["RABBITMQ_HOST"],
        credentials=credentials,
        connection_attempts=10,
        retry_delay=2,
        blocked_connection_timeout=30,
    )
    return pika.BlockingConnection(params)


def declare(channel):
    """Either client can start first. Bind the DLQ before any work queue."""
    channel.exchange_declare(exchange=DLX, exchange_type="fanout", durable=True)
    channel.queue_declare(queue=DLQ, durable=True)
    channel.queue_bind(exchange=DLX, queue=DLQ)

    channel.exchange_declare(exchange=EXCHANGE, exchange_type="direct", durable=True)
    for operation, queue in QUEUES.items():
        channel.queue_declare(
            queue=queue, durable=True, arguments={"x-dead-letter-exchange": DLX}
        )
        channel.queue_bind(exchange=EXCHANGE, queue=queue, routing_key=operation)
