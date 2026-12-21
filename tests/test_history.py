from jun_wifi_lab.storage.history import HistoryStore


def test_save_measurement(tmp_path):
    store = HistoryStore(tmp_path / "test.db")
    record_id = store.save(rssi=-45, noise=-92)

    row = store.recent()[0]

    assert row["id"] == record_id
    assert row["rssi"] == -45
    assert row["noise"] == -92
    assert row["snr"] == 47


def test_missing_values(tmp_path):
    store = HistoryStore(tmp_path / "test.db")
    store.save(rssi=-45)

    assert store.recent()[0]["snr"] is None


def test_persistence(tmp_path):
    path = tmp_path / "test.db"

    HistoryStore(path).save(rssi=-50, noise=-90)

    store = HistoryStore(path)

    assert store.recent()[0]["snr"] == 40


def test_recent_order(tmp_path):
    store = HistoryStore(tmp_path / "test.db")

    store.save(rssi=-40)
    store.save(rssi=-60)

    rows = store.recent(limit=1)

    assert len(rows) == 1
    assert rows[0]["rssi"] == -60


import pytest


@pytest.mark.parametrize(
    "value",
    [1, -151, 999, "-45", True, float("nan")]
)
@pytest.mark.parametrize("field", ["rssi", "noise"])
def test_invalid_signal(tmp_path, value, field):
    store = HistoryStore(tmp_path / "test.db")

    with pytest.raises(ValueError):
        store.save(**{field: value})

    assert store.recent() == []


@pytest.mark.parametrize(
    "limit",
    [0, -1, 10001, True, "10"]
)
def test_invalid_limit(tmp_path, limit):
    store = HistoryStore(tmp_path / "test.db")

    with pytest.raises(ValueError):
        store.recent(limit=limit)
