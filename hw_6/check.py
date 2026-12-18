"""Recreate both containers, retaining the named volume, then verify the saved row."""

import json
import os
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
API = "http://127.0.0.1:" + os.environ.get("APP_PORT", "8006") + "/api/calculations"
COMPOSE = ["docker", "compose"]
if subprocess.run(COMPOSE + ["version"], capture_output=True).returncode:
    COMPOSE = ["docker-compose"]


def run(*args):
    subprocess.run([*COMPOSE, *args], cwd=ROOT, check=True)


def check():
    run("up", "--build", "-d", "--wait")
    request = Request(
        API,
        data=json.dumps({"a": "0.1", "op": "add", "b": "0.2"}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=10) as response:
        row = json.load(response)
    if row["result"] != "0.3":
        raise SystemExit(f"Ожидалось 0.3, получено {row['result']}")
    print(f"До пересоздания контейнеров: {row}", flush=True)
    run("up", "-d", "--force-recreate", "--wait")
    with urlopen(API + "?limit=100", timeout=10) as response:
        if row not in json.load(response):
            raise SystemExit("Сохранённая запись пропала из истории.")
    print(f"OK: запись с id={row['id']} целиком сохранилась после пересоздания.")


if __name__ == "__main__":
    check()
