"""Tests for the Wi-Fi anomaly detection engine."""

from datetime import datetime, timedelta, timezone

import pytest

from jun_wifi_lab.core.anomaly import detect_anomalies


BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)


def sample(id, seconds, rssi=-40, noise=-90):
    return {
        "id": id,
        "timestamp": (
            BASE + timedelta(seconds=seconds)
        ).isoformat(),
        "rssi": rssi,
        "noise": noise,
        "snr": (
            rssi - noise
            if rssi is not None and noise is not None
            else None
        ),
    }


def event_types(rows):
    return [
        event["type"]
        for event in detect_anomalies(rows)
    ]


def test_empty_history():
    assert detect_anomalies([]) == []


def test_normal_signal():
    rows = [
        sample(1, 0, -37),
        sample(2, 30, -38),
        sample(3, 60, -36),
    ]
    assert detect_anomalies(rows) == []


@pytest.mark.parametrize("delta", [-10, -12, -20])
def test_signal_drop(delta):
    rows = [
        sample(1, 0, -40),
        sample(2, 30, -40 + delta),
    ]
    events = detect_anomalies(rows)

    assert events[0]["type"] == "SIGNAL_DROP"
    assert events[0]["value"] == delta


def test_drop_below_threshold():
    rows = [
        sample(1, 0, -40),
        sample(2, 30, -49),
    ]
    assert detect_anomalies(rows) == []


@pytest.mark.parametrize("delta", [10, 20, 33])
def test_signal_recovery(delta):
    rows = [
        sample(1, 0, -65),
        sample(2, 30, -65 + delta),
    ]
    events = detect_anomalies(rows)

    assert events[0]["type"] == "SIGNAL_RECOVERY"
    assert events[0]["value"] == delta


def test_low_signal():
    assert "LOW_SIGNAL" in event_types([
        sample(1, 0, -70, -91)
    ])


def test_signal_above_threshold():
    assert detect_anomalies([
        sample(1, 0, -69, -91)
    ]) == []


def test_low_snr():
    assert "LOW_SNR" in event_types([
        sample(1, 0, -60, -80)
    ])


def test_snr_above_threshold():
    assert detect_anomalies([
        sample(1, 0, -60, -81)
    ]) == []


def test_noise_spike():
    rows = [
        sample(1, 0, -40, -90),
        sample(2, 30, -40, -80),
    ]
    assert "NOISE_SPIKE" in event_types(rows)


def test_data_gap():
    rows = [
        sample(1, 0, -40),
        sample(2, 60, -55),
    ]
    assert event_types(rows) == ["DATA_GAP"]


def test_gap_boundary():
    rows = [
        sample(1, 0, -40),
        sample(2, 45, -40),
    ]
    assert detect_anomalies(rows) == []


def test_missing_signal():
    rows = [
        sample(1, 0, None, None),
        sample(2, 30, -40),
    ]
    assert detect_anomalies(rows) == []


def test_duplicate_timestamp():
    rows = [
        sample(1, 0, -40),
        sample(2, 0, -60),
    ]
    assert detect_anomalies(rows) == []


def test_chronological_sorting():
    rows = [
        sample(2, 30, -55),
        sample(1, 0, -40),
    ]
    assert event_types(rows) == ["SIGNAL_DROP"]


def test_real_world_signal_pattern():
    values = [-38, -50, -59, -62, -70, -37]
    noises = [-89, -91, -91, -91, -91, -90]

    rows = [
        sample(i + 21, i * 30, rssi, noise)
        for i, (rssi, noise)
        in enumerate(zip(values, noises))
    ]

    events = detect_anomalies(rows)

    assert [e["type"] for e in events] == [
        "SIGNAL_DROP",
        "LOW_SIGNAL",
        "SIGNAL_RECOVERY",
    ]

    assert [e["value"] for e in events] == [
        -12, -70, 33
    ]

    assert [e["sample_id"] for e in events] == [
        22, 25, 26
    ]
