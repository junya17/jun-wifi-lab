"""Tests for the unified Temporal Intelligence API."""

from datetime import datetime, timedelta, timezone
import sqlite3

import pytest
from fastapi.testclient import TestClient

from jun_wifi_lab.web import app as web
from jun_wifi_lab.storage.history import HistoryStore
from jun_wifi_lab.core.anomaly import detect_anomalies


@pytest.fixture
def store(tmp_path, monkeypatch):
    store = HistoryStore(
        tmp_path / "temporal.sqlite3"
    )

    monkeypatch.setattr(
        web, "get_history_store", lambda: store
    )

    return store


@pytest.fixture
def client(store):
    with TestClient(web.app) as client:
        yield client


def seed(store, old=False):
    now = datetime.now(timezone.utc)

    values = [-38, -50, -59, -62, -70, -37]
    noises = [-89, -91, -91, -91, -91, -90]

    with sqlite3.connect(store.db_path) as conn:
        for i, (rssi, noise) in enumerate(
            zip(values, noises)
        ):
            timestamp = (
                now - timedelta(seconds=180 - i * 30)
            ).isoformat()

            conn.execute(
                """
                INSERT INTO measurements
                    (timestamp, rssi, noise, snr)
                VALUES (?, ?, ?, ?)
                """,
                (timestamp, rssi, noise, rssi - noise),
            )

        if old:
            conn.execute(
                """
                INSERT INTO measurements
                    (timestamp, rssi, noise, snr)
                VALUES (?, ?, ?, ?)
                """,
                (
                    (now - timedelta(days=3)).isoformat(),
                    -40, -90, 50,
                ),
            )


def test_empty_history(client):
    response = client.get("/api/temporal")

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 0
    assert data["measurements"] == []
    assert data["anomalies"]["count"] == 0
    assert data["anomalies"]["events"] == []


def test_sample_consistency(client, store):
    seed(store)

    response = client.get("/api/temporal")

    assert response.status_code == 200

    data = response.json()

    ids = {
        row["id"]
        for row in data["measurements"]
    }

    assert data["count"] == 6

    assert all(
        event["sample_id"] in ids
        for event in data["anomalies"]["events"]
    )


def test_engine_consistency(client, store):
    seed(store)

    data = client.get("/api/temporal").json()

    expected = detect_anomalies(
        data["measurements"]
    )

    assert data["anomalies"]["events"] == expected


def test_event_summary(client, store):
    seed(store)

    data = client.get("/api/temporal").json()
    anomalies = data["anomalies"]

    assert anomalies["count"] == 3
    assert anomalies["warnings"] == 2
    assert anomalies["info"] == 1

    assert (
        anomalies["warnings"] + anomalies["info"]
        == anomalies["count"]
    )


def test_time_range(client, store):
    seed(store, old=True)

    data = client.get(
        "/api/temporal?minutes=1440"
    ).json()

    assert data["count"] == 6
    assert data["minutes"] == 1440


def test_all_history(client, store):
    seed(store, old=True)

    data = client.get(
        "/api/temporal?all_history=true"
    ).json()

    assert data["count"] == 7
    assert data["minutes"] is None
    assert data["anomalies"]["count"] == 4


def test_limit(client, store):
    seed(store)

    data = client.get(
        "/api/temporal?limit=2"
    ).json()

    assert data["count"] == 2
    assert len(data["measurements"]) == 2

    assert data["anomalies"]["events"] == (
        detect_anomalies(data["measurements"])
    )


@pytest.mark.parametrize(
    "query",
    [
        "minutes=0",
        "minutes=1441",
        "minutes=abc",
        "limit=0",
        "limit=10001",
        "limit=abc",
        "all_history=invalid",
    ],
)
def test_invalid_parameters(client, query):
    response = client.get(
        f"/api/temporal?{query}"
    )

    assert response.status_code == 422


def test_storage_failure(client, monkeypatch):
    def fail():
        raise RuntimeError("Storage unavailable")

    monkeypatch.setattr(
        web, "get_history_store", fail
    )

    response = client.get("/api/temporal")

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Temporal analysis failed"
    )
