import pytest

from jun_wifi_lab.core.overlap import (
    get_frequency_range,
    calculate_overlap,
)

from jun_wifi_lab.core.channel import analyze_channel


def make_ap(channel, width, offset=None):
    return {
        "ap_id": 1,
        "band": "2.4 GHz",
        "channel": channel,
        "width_mhz": width,
        "secondary_offset": offset,
        "rssi": -70,
    }


def test_ht40_above_range():
    result = get_frequency_range(
        make_ap(3, 40, 1)
    )

    assert result == {
        "center_mhz": 2432,
        "lower_mhz": 2412,
        "upper_mhz": 2452,
    }


def test_ht40_below_range():
    result = get_frequency_range(
        make_ap(11, 40, -1)
    )

    assert result == {
        "center_mhz": 2452,
        "lower_mhz": 2432,
        "upper_mhz": 2472,
    }


def test_ht40_unknown_offset():
    assert get_frequency_range(
        make_ap(11, 40)
    ) is None


def test_ht40_invalid_offset():
    assert get_frequency_range(
        make_ap(13, 40, 1)
    ) is None


def test_ht40_overlap():
    a = get_frequency_range(
        make_ap(3, 40, 1)
    )

    b = get_frequency_range(
        make_ap(6, 20)
    )

    assert calculate_overlap(a, b) == 20


def test_ht40_interference():
    result = analyze_channel(
        [make_ap(11, 40, -1)],
        channel=11,
    )

    assert result["overlapping_count"] == 1
    assert result["skipped_ap_ids"] == []

    assert result["total_interference_dbm"] == (
        pytest.approx(-73.0102999566)
    )
