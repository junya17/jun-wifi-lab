import pytest

from fastapi.testclient import TestClient

from jun_wifi_lab.web import app as web
from jun_wifi_lab.storage.history import HistoryStore


@pytest.fixture
def client(tmp_path, monkeypatch):
    store = HistoryStore(
        tmp_path / "history.sqlite3"
    )

    store.save(rssi=-40, noise=-90)

    monkeypatch.setattr(
        web, "get_history_store", lambda: store
    )

    with TestClient(web.app) as client:
        yield client


def test_range_api(client):
    response = client.get(
        "/api/history?minutes=15&limit=1000"
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1


@pytest.mark.parametrize(
    "minutes", [0, -1, 1441, "abc", "1.5"]
)
def test_invalid_minutes(client, minutes):
    response = client.get(
        f"/api/history?minutes={minutes}"
    )

    assert response.status_code == 422


def test_backward_compatibility(client):
    response = client.get("/api/history")

    assert response.status_code == 200
    assert response.json()["count"] == 1
