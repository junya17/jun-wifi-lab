import pytest
from fastapi.testclient import TestClient

from jun_wifi_lab.web import app as web
from jun_wifi_lab.core import measurement
from jun_wifi_lab.storage.history import HistoryStore


@pytest.fixture
def history_client(tmp_path, monkeypatch):
    store = HistoryStore(tmp_path / "test.db")

    monkeypatch.setattr(
        web, "get_history_store", lambda: store
    )

    monkeypatch.setattr(
        measurement,
        "collect_wifi",
        lambda: {"rssi": -37, "noise": -89},
    )

    with TestClient(web.app) as client:
        yield client, store


def test_empty_history(history_client):
    client, store = history_client

    response = client.get("/api/history")

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_record_and_retrieve(history_client):
    client, store = history_client

    response = client.post("/api/history/record")

    assert response.status_code == 200
    assert response.json()["snr"] == 52

    response = client.get("/api/history")

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["measurements"][0]["snr"] == 52


@pytest.mark.parametrize(
    "limit", [0, -1, 10001, "abc"]
)
def test_invalid_limit(history_client, limit):
    client, store = history_client

    response = client.get(
        "/api/history", params={"limit": limit}
    )

    assert response.status_code == 422


def test_measurement_conflict(history_client):
    client, store = history_client

    web.measurement_lock.acquire()

    try:
        response = client.post("/api/history/record")
        assert response.status_code == 409
        assert store.recent() == []
    finally:
        web.measurement_lock.release()


def test_measurement_failure(history_client, monkeypatch):
    client, store = history_client

    def fail():
        raise RuntimeError("Measurement failed")

    monkeypatch.setattr(
        measurement, "collect_wifi", fail
    )

    response = client.post("/api/history/record")

    assert response.status_code == 503
    assert store.recent() == []

    assert web.measurement_lock.acquire(blocking=False)
    web.measurement_lock.release()
