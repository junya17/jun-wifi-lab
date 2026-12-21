import sqlite3

from datetime import datetime, timedelta, timezone

import pytest

from jun_wifi_lab.storage.history import HistoryStore


@pytest.fixture
def store(tmp_path):
    db = tmp_path / "history.sqlite3"
    store = HistoryStore(db)

    now = datetime.now(timezone.utc)

    with sqlite3.connect(db) as conn:
        for minutes in [120, 30, 10, 2, 1]:
            timestamp = (
                now - timedelta(minutes=minutes)
            ).isoformat()

            conn.execute(
                """
                INSERT INTO measurements
                    (timestamp, rssi, noise, snr)
                VALUES (?, ?, ?, ?)
                """,
                (timestamp, -40, -90, 50),
            )

    return store


@pytest.mark.parametrize(
    "minutes, expected",
    [(5, 2), (15, 3), (60, 4), (1440, 5)]
)
def test_time_range(store, minutes, expected):
    assert len(
        store.recent_minutes(minutes)
    ) == expected


def test_range_order(store):
    rows = store.recent_minutes(60)

    timestamps = [
        row["timestamp"] for row in rows
    ]

    assert timestamps == sorted(
        timestamps, reverse=True
    )


def test_range_limit(store):
    assert len(
        store.recent_minutes(1440, limit=2)
    ) == 2


@pytest.mark.parametrize(
    "minutes", [0, -1, 1441, True, "15", 1.5]
)
def test_invalid_range(store, minutes):
    with pytest.raises(ValueError):
        store.recent_minutes(minutes)


@pytest.mark.parametrize(
    "limit", [0, -1, 10001, True, "100"]
)
def test_invalid_limit(store, limit):
    with pytest.raises(ValueError):
        store.recent_minutes(15, limit=limit)


def test_empty_range(tmp_path):
    store = HistoryStore(
        tmp_path / "empty.sqlite3"
    )

    assert store.recent_minutes(15) == []
