import os

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

PATH = "/api/calculations"


@pytest.fixture
def url(tmp_path):
    return os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tmp_path}/history.db"


def test_history_survives_restart(url):
    with TestClient(create_app(url)) as client:
        assert client.get("/healthz").json()["status"] == "ok"
        assert client.get("/readyz").status_code == 200
        response = client.post(PATH, json={"a": "6.25", "op": "mul", "b": "4"})
        assert response.status_code == 201
        row = response.json()
        assert row["result"] == "25" and row["pod"] and row["created_at"]
    with TestClient(create_app(url)) as client:
        assert client.get(PATH + "?limit=1").json() == [row]
        client.post(PATH, json={"a": 1, "op": "sub", "b": 2})
        assert client.get(PATH + "?limit=2").json()[1] == row
        assert client.get(PATH + "?limit=101").status_code == 422


@pytest.mark.parametrize(
    "op,b", [("div", 0), ("div", "-0.00"), ("unknown", 1), ("add", "inf")]
)
def test_bad_request_does_not_change_history(url, op, b):
    with TestClient(create_app(url)) as client:
        before = client.get(PATH).json()
        response = client.post(PATH, json={"a": 10, "op": op, "b": b})
        assert response.status_code == 422
        assert client.get(PATH).json() == before


def test_ui(url):
    with TestClient(create_app(url)) as client:
        assert "CloudCalc" in client.get("/").text
        assert client.get("/app.js").status_code == 200
        assert client.get("/style.css").status_code == 200
