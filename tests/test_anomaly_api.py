"""Tests for the anomaly detection API."""

import sqlite3

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from jun_wifi_lab.web import app as web
from jun_wifi_lab.storage.history import HistoryStore


@pytest.fixture
def store(tmp_path, monkeypatch):
    store = HistoryStore(
        tmp_path / "history.sqlite3"
    )

    monkeypatch.setattr(
        web, "get_history_store", lambda: store
    )

    return store


@pytest.fixture
def client(store):
    with TestClient(web.app) as client:
        yield client


def seed_measurements(store):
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
                (
                    timestamp,
                    rssi,
                    noise,
                    rssi - noise,
                ),
            )


def test_empty_history(client):
    response = client.get("/api/anomalies")

    assert response.status_code == 200

    data = response.json()

    assert data["samples"] == 0
    assert data["count"] == 0
    assert data["events"] == []
    assert sum(data["summary"].values()) == 0


def test_anomaly_detection(client, store):
    seed_measurements(store)

    response = client.get(
        "/api/anomalies?minutes=15"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["samples"] == 6
    assert data["count"] == 3

    assert [
        event["type"]
        for event in data["events"]
    ] == [
        "SIGNAL_DROP",
        "LOW_SIGNAL",
        "SIGNAL_RECOVERY",
    ]


def test_summary(client, store):
    seed_measurements(store)

    data = client.get(
        "/api/anomalies"
    ).json()

    assert data["summary"] == {
        "SIGNAL_DROP": 1,
        "SIGNAL_RECOVERY": 1,
        "LOW_SIGNAL": 1,
        "LOW_SNR": 0,
        "NOISE_SPIKE": 0,
        "DATA_GAP": 0,
    }

    assert sum(
        data["summary"].values()
    ) == data["count"]


def test_limit(client, store):
    seed_measurements(store)

    data = client.get(
        "/api/anomalies?limit=2"
    ).json()

    assert data["samples"] == 2


def test_time_range(client, store):
    seed_measurements(store)

    data = client.get(
        "/api/anomalies?minutes=1"
    ).json()

    assert data["samples"] == 1
    assert data["count"] == 0


@pytest.mark.parametrize(
    "minutes", [0, -1, 1441, "abc", "1.5"]
)
def test_invalid_minutes(client, minutes):
    response = client.get(
        f"/api/anomalies?minutes={minutes}"
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "limit", [0, -1, 10001, "abc", "1.5"]
)
def test_invalid_limit(client, limit):
    response = client.get(
        f"/api/anomalies?limit={limit}"
    )

    assert response.status_code == 422


def test_storage_failure(client, monkeypatch):
    def fail():
        raise RuntimeError("Storage unavailable")

    monkeypatch.setattr(
        web, "get_history_store", fail
    )

    response = client.get("/api/anomalies")

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Anomaly analysis failed"
    )
