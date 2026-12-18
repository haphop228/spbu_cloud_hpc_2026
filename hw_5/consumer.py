"""Acknowledge a calculation only after logging its result."""

import json
import operator

from broker import QUEUES, connect, declare

OPERATIONS = {
    "add": operator.add,
    "sub": operator.sub,
    "mul": operator.mul,
    "div": operator.truediv,
}


def calculate(operation, body):
    if operation not in OPERATIONS:
        raise ValueError("unknown operation")
    data = json.loads(body)
    if not isinstance(data, dict) or set(data) != {"a", "b"}:
        raise ValueError("expected an object with a and b")
    if any(type(n) is not int or abs(n) > 10**9 for n in data.values()):
        raise ValueError("operands must be integers between -10^9 and 10^9")
    return OPERATIONS[operation](data["a"], data["b"])


def handle(channel, method, properties, body):
    label = f"id={properties.message_id} op={method.routing_key}"
    try:
        result = calculate(method.routing_key, body)
    except (ValueError, RecursionError, ZeroDivisionError) as error:
        print(f"rejected {label} reason={error}")
        channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
    else:
        print(f"ok {label} result={result}")
        channel.basic_ack(delivery_tag=method.delivery_tag)


def main():
    with connect() as connection:
        channel = connection.channel()
        declare(channel)
        channel.basic_qos(prefetch_count=1)
        for queue in QUEUES.values():
            channel.basic_consume(
                queue=queue, on_message_callback=handle, auto_ack=False
            )
        channel.start_consuming()


if __name__ == "__main__":
    main()
