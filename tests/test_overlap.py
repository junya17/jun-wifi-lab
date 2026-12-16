import pytest

from jun_wifi_lab.core.overlap import (
    get_frequency_range,
    calculate_overlap,
    analyze_overlap,
)


def make_ap(ap_id, band, channel, width):
    return {
        "ap_id": ap_id,
        "band": band,
        "channel": channel,
        "width_mhz": width,
    }


def test_24ghz_channel_1():
    ap = make_ap(1, "2.4 GHz", 1, 20)

    result = get_frequency_range(ap)

    assert result["center_mhz"] == 2412
    assert result["lower_mhz"] == 2402
    assert result["upper_mhz"] == 2422


def test_5ghz_80mhz():
    ap = make_ap(1, "5 GHz", 52, 80)

    result = get_frequency_range(ap)

    assert result["center_mhz"] == 5290
    assert result["lower_mhz"] == 5250
    assert result["upper_mhz"] == 5330


def test_partial_overlap():
    a = get_frequency_range(
        make_ap(1, "2.4 GHz", 1, 20)
    )
    b = get_frequency_range(
        make_ap(2, "2.4 GHz", 3, 20)
    )

    assert calculate_overlap(a, b) == 10


def test_full_overlap():
    a = get_frequency_range(
        make_ap(1, "2.4 GHz", 1, 20)
    )

    assert calculate_overlap(a, a) == 20


def test_no_overlap():
    a = get_frequency_range(
        make_ap(1, "2.4 GHz", 1, 20)
    )
    b = get_frequency_range(
        make_ap(2, "2.4 GHz", 6, 20)
    )

    assert calculate_overlap(a, b) == 0


def test_touching_boundaries():
    a = get_frequency_range(
        make_ap(1, "2.4 GHz", 1, 20)
    )
    b = get_frequency_range(
        make_ap(2, "2.4 GHz", 5, 20)
    )

    assert calculate_overlap(a, b) == 0


def test_unsupported_width():
    ap = make_ap(1, "2.4 GHz", 11, 40)

    assert get_frequency_range(ap) is None


def test_analyze_overlap():
    networks = [
        make_ap(1, "2.4 GHz", 1, 20),
        make_ap(2, "2.4 GHz", 3, 20),
        make_ap(3, "2.4 GHz", 11, 40),
    ]

    report = analyze_overlap(networks)

    assert len(report["networks"]) == 2
    assert len(report["overlaps"]) == 1
    assert report["skipped_ap_ids"] == [3]

    pair = report["overlaps"][0]

    assert pair["overlap_mhz"] == 10
    assert pair["overlap_a_percent"] == 50
    assert pair["overlap_b_percent"] == 50
