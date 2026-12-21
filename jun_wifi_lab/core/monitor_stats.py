"""Thread-safe monitoring statistics."""

from datetime import datetime, timezone
from threading import Lock


class MonitorStats:
    def __init__(self):
        self._lock = Lock()
        self._success = 0
        self._failure = 0
        self._skipped = 0
        self._last_success = None
        self._last_failure = None

    def record_success(self):
        with self._lock:
            self._success += 1
            self._last_success = datetime.now(
                timezone.utc
            ).isoformat()

    def record_failure(self):
        with self._lock:
            self._failure += 1
            self._last_failure = datetime.now(
                timezone.utc
            ).isoformat()

    def record_skipped(self):
        with self._lock:
            self._skipped += 1

    def snapshot(self):
        with self._lock:
            total = (
                self._success
                + self._failure
                + self._skipped
            )

            return {
                "total": total,
                "success": self._success,
                "failure": self._failure,
                "skipped": self._skipped,
                "success_rate": (
                    round(self._success / total * 100, 2)
                    if total else None
                ),
                "last_success": self._last_success,
                "last_failure": self._last_failure,
            }
