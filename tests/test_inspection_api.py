"""Tests for event inspection API."""

import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from jun_wifi_lab.web import app as web
from jun_wifi_lab.storage.history import HistoryStore
from jun_wifi_lab.core.anomaly import detect_anomalies


CENTER = datetime(
    2026, 12, 21, 8, 52, 17,
    tzinfo=timezone.utc,
)

URL = "/api/temporal/inspect"


@pytest.fixture
def store(tmp_path, monkeypatch):
    store = HistoryStore(
        tmp_path / "inspection.sqlite3"
    )

    monkeypatch.setattr(
        web, "get_history_store", lambda: store
    )

    return store


@pytest.fixture
def client(store):
    with TestClient(web.app) as client:
        yield client


def seed(store):
    values = [-38, -50, -59, -62, -70, -37]

    with sqlite3.connect(store.db_path) as conn:
        for i, rssi in enumerate(values):
            timestamp = (
                CENTER
                + timedelta(seconds=(i - 1) * 30)
            ).isoformat()

            conn.execute(
                """
                INSERT INTO measurements
                    (timestamp, rssi, noise, snr)
                VALUES (?, ?, ?, ?)
                """,
                (timestamp, rssi, -91, rssi + 91),
            )


def inspect(client, center=None, minutes=5):
    return client.get(
        URL,
        params={
            "center": center or CENTER.isoformat(),
            "minutes": minutes,
        },
    )


def test_empty_history(client):
    response = inspect(client)

    assert response.status_code == 200
    data = response.json()

    assert data["mode"] == "inspection"
    assert data["count"] == 0
    assert data["anomalies"]["events"] == []


def test_inspection_window(client, store):
    seed(store)

    data = inspect(client).json()

    assert data["window_minutes"] == 10
    assert data["count"] == 6

    assert datetime.fromisoformat(data["start"]) == (
        CENTER - timedelta(minutes=5)
    )

    assert datetime.fromisoformat(data["end"]) == (
        CENTER + timedelta(minutes=5)
    )


def test_timezone_conversion(client):
    data = inspect(
        client,
        center="2026-12-21T17:52:17+09:00",
    ).json()

    assert datetime.fromisoformat(
        data["center"]
    ) == CENTER


def test_anomaly_consistency(client, store):
    seed(store)

    data = inspect(client).json()

    assert data["anomalies"]["events"] == (
        detect_anomalies(data["measurements"])
    )

    assert data["anomalies"]["count"] == 3
    assert data["anomalies"]["warnings"] == 2
    assert data["anomalies"]["info"] == 1


def test_window_filter(client, store):
    seed(store)

    data = inspect(client, minutes=1).json()

    assert data["count"] == 4

    start = datetime.fromisoformat(data["start"])
    end = datetime.fromisoformat(data["end"])

    for row in data["measurements"]:
        timestamp = datetime.fromisoformat(
            row["timestamp"]
        )

        assert start <= timestamp <= end


def test_chronological_order(client, store):
    seed(store)

    data = inspect(client).json()

    timestamps = [
        row["timestamp"]
        for row in data["measurements"]
    ]

    assert timestamps == sorted(timestamps)


@pytest.mark.parametrize(
    "minutes", [0, -1, 61, "abc", "1.5"]
)
def test_invalid_minutes(client, minutes):
    assert inspect(
        client, minutes=minutes
    ).status_code == 422


@pytest.mark.parametrize(
    "center",
    [
        "invalid",
        "2026-12-21T17:52:17",
    ],
)
def test_invalid_center(client, center):
    assert inspect(
        client, center=center
    ).status_code == 422


def test_missing_center(client):
    assert client.get(URL).status_code == 422


def test_storage_failure(client, monkeypatch):
    def fail():
        raise RuntimeError("Storage unavailable")

    monkeypatch.setattr(
        web, "get_history_store", fail
    )

    response = inspect(client)

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Inspection analysis failed"
    )
