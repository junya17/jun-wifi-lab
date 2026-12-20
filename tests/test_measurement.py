import pytest

from jun_wifi_lab.core import measurement
from jun_wifi_lab.storage.history import HistoryStore


def test_record_measurement(tmp_path, monkeypatch):
    store = HistoryStore(tmp_path / "test.db")

    monkeypatch.setattr(
        measurement,
        "collect_wifi",
        lambda: {"rssi": -37, "noise": -89},
    )

    result = measurement.record_measurement(store)

    assert result["rssi"] == -37
    assert result["noise"] == -89
    assert result["snr"] == 52
    assert store.recent()[0]["snr"] == 52


def test_no_signal(tmp_path, monkeypatch):
    store = HistoryStore(tmp_path / "test.db")

    monkeypatch.setattr(
        measurement,
        "collect_wifi",
        lambda: {"rssi": None, "noise": None},
    )

    with pytest.raises(RuntimeError):
        measurement.record_measurement(store)

    assert store.recent() == []


def test_collection_failure(tmp_path, monkeypatch):
    store = HistoryStore(tmp_path / "test.db")

    def fail():
        raise RuntimeError("Measurement failed")

    monkeypatch.setattr(
        measurement, "collect_wifi", fail
    )

    with pytest.raises(RuntimeError):
        measurement.record_measurement(store)

    assert store.recent() == []


def test_invalid_measurement(tmp_path, monkeypatch):
    store = HistoryStore(tmp_path / "test.db")

    monkeypatch.setattr(
        measurement,
        "collect_wifi",
        lambda: {"rssi": 999, "noise": -89},
    )

    with pytest.raises(ValueError):
        measurement.record_measurement(store)

    assert store.recent() == []
