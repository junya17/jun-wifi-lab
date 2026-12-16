"""Thread-safe, bounded Wi-Fi scan snapshot storage."""

from collections import OrderedDict
from copy import deepcopy
from threading import Lock
from time import monotonic
from uuid import uuid4


class SnapshotManager:

    def __init__(
        self,
        ttl_seconds=300,
        max_snapshots=32,
        clock=monotonic,
    ):
        if ttl_seconds <= 0:
            raise ValueError("Invalid snapshot TTL")

        if max_snapshots <= 0:
            raise ValueError("Invalid snapshot capacity")

        self.ttl_seconds = ttl_seconds
        self.max_snapshots = max_snapshots
        self._clock = clock
        self._snapshots = OrderedDict()
        self._lock = Lock()

    def _purge_expired(self, now):
        expired = [
            snapshot_id
            for snapshot_id, entry
            in self._snapshots.items()
            if now >= entry["expires_at"]
        ]

        for snapshot_id in expired:
            del self._snapshots[snapshot_id]

    def create(self, networks):
        snapshot_id = str(uuid4())
        data = deepcopy(list(networks))

        with self._lock:
            now = self._clock()

            self._purge_expired(now)

            while len(self._snapshots) >= self.max_snapshots:
                self._snapshots.popitem(last=False)

            self._snapshots[snapshot_id] = {
                "networks": data,
                "expires_at": now + self.ttl_seconds,
            }

        return snapshot_id

    def get(self, snapshot_id):
        with self._lock:
            self._purge_expired(self._clock())

            entry = self._snapshots.get(snapshot_id)

            if entry is None:
                return None

            return deepcopy(entry["networks"])

    def count(self):
        with self._lock:
            self._purge_expired(self._clock())

            return len(self._snapshots)

    def clear(self):
        with self._lock:
            self._snapshots.clear()
