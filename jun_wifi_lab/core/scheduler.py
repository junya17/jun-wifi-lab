"""Background Wi-Fi measurement scheduler."""

import logging
import math
from threading import Event, Lock, Thread

logger = logging.getLogger(__name__)


class MeasurementScheduler:
    def __init__(self, task, interval=30):
        if (
            type(interval) not in (int, float)
            or not math.isfinite(interval)
            or not 1 <= interval <= 86400
        ):
            raise ValueError("Invalid measurement interval")

        self.task = task
        self.interval = interval

        self._stop_event = Event()
        self._lock = Lock()
        self._lifecycle_lock = Lock()
        self._thread = None

    @property
    def running(self):
        with self._lock:
            return (
                self._thread is not None
                and self._thread.is_alive()
            )

    def start(self):
        with self._lifecycle_lock:
            return self._start()

    def _start(self):
        with self._lock:
            if (
                self._thread is not None
                and self._thread.is_alive()
            ):
                return False

            self._stop_event.clear()

            self._thread = Thread(
                target=self._run,
                name="wifi-measurement",
                daemon=True,
            )

            self._thread.start()
            return True

    def stop(self, timeout=10):
        with self._lifecycle_lock:
            return self._stop(timeout)

    def _stop(self, timeout):
        with self._lock:
            thread = self._thread
            self._stop_event.set()

        if thread is not None:
            thread.join(timeout=timeout)
            return not thread.is_alive()

        return True

    def _run(self):
        while not self._stop_event.is_set():
            try:
                self.task()
            except Exception:
                logger.exception(
                    "Scheduled measurement failed"
                )

            if self._stop_event.wait(self.interval):
                break
