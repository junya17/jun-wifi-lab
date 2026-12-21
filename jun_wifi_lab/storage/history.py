"""Persistent Wi-Fi measurement history."""

import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path


class HistoryStore:
    def __init__(self, db_path="data/wifi_history.sqlite3"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with closing(self._connect()) as conn, conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS measurements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    rssi INTEGER,
                    noise INTEGER,
                    snr INTEGER
                )
            """)

            conn.execute(
                "CREATE INDEX IF NOT EXISTS "
                "idx_measurements_timestamp "
                "ON measurements(timestamp)"
            )

    def _connect(self):
        return sqlite3.connect(self.db_path, timeout=5)

    @staticmethod
    def _validate_signal(value, name):
        if value is None:
            return

        if type(value) is not int:
            raise ValueError(f"{name} must be an integer")

        if not -150 <= value <= 0:
            raise ValueError(f"{name} out of range")

    def save(self, rssi=None, noise=None):
        self._validate_signal(rssi, "RSSI")
        self._validate_signal(noise, "Noise")

        snr = (
            rssi - noise
            if rssi is not None and noise is not None
            else None
        )

        timestamp = datetime.now(timezone.utc).isoformat()

        with closing(self._connect()) as conn, conn:
            cursor = conn.execute(
                """
                INSERT INTO measurements
                    (timestamp, rssi, noise, snr)
                VALUES (?, ?, ?, ?)
                """,
                (timestamp, rssi, noise, snr),
            )
            return cursor.lastrowid

    def recent(self, limit=100):
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("Invalid history limit")

        with closing(self._connect()) as conn, conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute(
                """
                SELECT id, timestamp, rssi, noise, snr
                FROM measurements
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [dict(row) for row in rows]


    def recent_minutes(self, minutes, limit=10000):
        if type(minutes) is not int or not 1 <= minutes <= 1440:
            raise ValueError("Invalid time range")

        if type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("Invalid history limit")

        cutoff = (
            datetime.now(timezone.utc)
            - timedelta(minutes=minutes)
        ).isoformat(timespec="microseconds")

        with closing(self._connect()) as conn, conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute(
                """
                SELECT id, timestamp, rssi, noise, snr
                FROM measurements
                WHERE timestamp >= ?
                ORDER BY timestamp DESC, id DESC
                LIMIT ?
                """,
                (cutoff, limit),
            ).fetchall()

        return [dict(row) for row in rows]


    def between(self, start, end, limit=10000):
        """Retrieve measurements within a UTC time window."""

        if type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("Invalid history limit")

        if start.utcoffset() is None or end.utcoffset() is None:
            raise ValueError("Timezone required")

        if start >= end:
            raise ValueError("Invalid time window")

        start = start.astimezone(timezone.utc).isoformat()
        end = end.astimezone(timezone.utc).isoformat()

        with closing(self._connect()) as conn, conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute(
                """
                SELECT id, timestamp, rssi, noise, snr
                FROM measurements
                WHERE julianday(timestamp) >= julianday(?)
                  AND julianday(timestamp) <= julianday(?)
                ORDER BY timestamp ASC, id ASC
                LIMIT ?
                """,
                (start, end, limit),
            ).fetchall()

        return [dict(row) for row in rows]
