from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import pytest

from jun_wifi_lab.core.snapshot import SnapshotManager


class FakeClock:

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def network(ap_id=1, rssi=-40):
    return {
        "ap_id": ap_id,
        "rssi": rssi,
        "channel": 1,
        "band": "2.4 GHz",
        "width_mhz": 20,
    }


def test_create_and_restore():
    manager = SnapshotManager()
    networks = [network()]

    snapshot_id = manager.create(networks)

    assert manager.get(snapshot_id) == networks


def test_uuid_format():
    manager = SnapshotManager()

    snapshot_id = manager.create([])

    assert UUID(snapshot_id).version == 4


def test_unique_ids():
    manager = SnapshotManager()

    first = manager.create([])
    second = manager.create([])

    assert first != second


def test_unknown_snapshot():
    manager = SnapshotManager()

    assert manager.get("unknown") is None


def test_empty_snapshot():
    manager = SnapshotManager()

    snapshot_id = manager.create([])

    assert manager.get(snapshot_id) == []


def test_input_mutation_protection():
    manager = SnapshotManager()
    networks = [network()]

    snapshot_id = manager.create(networks)

    networks[0]["rssi"] = -90

    assert manager.get(snapshot_id)[0]["rssi"] == -40


def test_output_mutation_protection():
    manager = SnapshotManager()

    snapshot_id = manager.create([network()])

    restored = manager.get(snapshot_id)
    restored[0]["rssi"] = -90

    assert manager.get(snapshot_id)[0]["rssi"] == -40


def test_snapshot_isolation():
    manager = SnapshotManager()

    first = manager.create([network(rssi=-30)])
    second = manager.create([network(rssi=-70)])

    assert manager.get(first)[0]["rssi"] == -30
    assert manager.get(second)[0]["rssi"] == -70


def test_expiration():
    clock = FakeClock()

    manager = SnapshotManager(
        ttl_seconds=300,
        clock=clock,
    )

    snapshot_id = manager.create([network()])

    clock.advance(299)
    assert manager.get(snapshot_id) is not None

    clock.advance(1)
    assert manager.get(snapshot_id) is None
    assert manager.count() == 0


def test_capacity_limit():
    manager = SnapshotManager(max_snapshots=2)

    first = manager.create([network(1)])
    second = manager.create([network(2)])
    third = manager.create([network(3)])

    assert manager.count() == 2
    assert manager.get(first) is None
    assert manager.get(second) is not None
    assert manager.get(third) is not None


def test_expired_entries_purged_on_create():
    clock = FakeClock()

    manager = SnapshotManager(
        ttl_seconds=10,
        clock=clock,
    )

    first = manager.create([network(1)])

    clock.advance(10)

    second = manager.create([network(2)])

    assert manager.count() == 1
    assert manager.get(first) is None
    assert manager.get(second) is not None


def test_clear():
    manager = SnapshotManager()

    snapshot_id = manager.create([network()])

    manager.clear()

    assert manager.count() == 0
    assert manager.get(snapshot_id) is None


@pytest.mark.parametrize("ttl", [0, -1])
def test_invalid_ttl(ttl):
    with pytest.raises(ValueError):
        SnapshotManager(ttl_seconds=ttl)


@pytest.mark.parametrize("capacity", [0, -1])
def test_invalid_capacity(capacity):
    with pytest.raises(ValueError):
        SnapshotManager(max_snapshots=capacity)


def test_concurrent_access():
    manager = SnapshotManager(max_snapshots=100)

    def worker(index):
        data = [network(ap_id=index)]

        snapshot_id = manager.create(data)

        assert manager.get(snapshot_id) == data

        return snapshot_id

    with ThreadPoolExecutor(max_workers=8) as executor:
        ids = list(executor.map(worker, range(100)))

    assert len(set(ids)) == 100
    assert manager.count() == 100
