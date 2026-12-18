"""Check the frontend, calculation history and load balancing through one URL."""

import json
import sys
from decimal import Decimal
from urllib.request import Request, urlopen


def check(base_url: str) -> None:
    def request(path: str, payload: dict | None = None) -> bytes:
        body = json.dumps(payload).encode() if payload is not None else None
        req = Request(base_url + path, data=body)
        if body:
            req.add_header("Content-Type", "application/json")
        with urlopen(req, timeout=10) as response:
            return response.read()

    if b"<html" not in request("/").lower():
        raise SystemExit("Nginx не вернул HTML по адресу /")
    request("/healthz")
    request("/readyz")
    print("Frontend, backend и БД доступны.")

    pods = set()
    for _ in range(24):
        row = json.loads(request("/api/calculations", {"a": "2", "b": "3", "op": "add"}))
        if Decimal(str(row["result"])) != 5:
            raise SystemExit(f"Ожидалось 2 + 3 = 5, получено {row['result']}")
        pods.add(row["pod"])
        if len(pods) == 3:
            break

    history = json.loads(request("/api/calculations"))
    if not any(item["id"] == row["id"] for item in history):
        raise SystemExit("Последний расчёт не найден в истории.")
    print("Результат 2 + 3 = 5 сохранён. Ответили", ", ".join(sorted(pods)))
    if len(pods) < 2:
        raise SystemExit("Все 24 ответа от одной реплики. Проверьте Service и состояние Pod.")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("Использование: python3 scripts/check.py [http://IP:8080]")
    check(sys.argv[1].rstrip("/") if len(sys.argv) == 2 else "http://127.0.0.1:8080")
