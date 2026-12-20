"""Persistent Wi-Fi measurement history."""

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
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
