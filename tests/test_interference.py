import math

import pytest

from jun_wifi_lab.core.interference import (
    mw_to_dbm,
    estimate_interference,
)


def test_mw_to_dbm():
    assert mw_to_dbm(1) == pytest.approx(0)
    assert mw_to_dbm(10) == pytest.approx(10)
    assert mw_to_dbm(0.1) == pytest.approx(-10)


def test_zero_power():
    assert mw_to_dbm(0) is None


def test_negative_power():
    with pytest.raises(ValueError):
        mw_to_dbm(-1)


def test_half_overlap():
    result = estimate_interference(-53, 10, 20)

    assert result["overlap_ratio"] == 0.5

    assert result["estimated_interference_dbm"] == (
        pytest.approx(-56.0102999566)
    )


def test_full_overlap():
    result = estimate_interference(-53, 20, 20)

    assert result["overlap_ratio"] == 1
    assert result["estimated_interference_dbm"] == (
        pytest.approx(-53)
    )


def test_no_overlap():
    result = estimate_interference(-53, 0, 20)

    assert result["estimated_interference_mw"] == 0
    assert result["estimated_interference_dbm"] is None


@pytest.mark.parametrize("width", [0, -20])
def test_invalid_width(width):
    with pytest.raises(ValueError):
        estimate_interference(-53, 10, width)


@pytest.mark.parametrize("overlap", [-1, 21])
def test_invalid_overlap(overlap):
    with pytest.raises(ValueError):
        estimate_interference(-53, overlap, 20)


@pytest.mark.parametrize("value", [
    math.nan,
    math.inf,
    -math.inf,
])
def test_nonfinite_input(value):
    with pytest.raises(ValueError):
        estimate_interference(value, 10, 20)


from jun_wifi_lab.core.interference import (
    aggregate_interference,
)


def test_aggregate_empty():
    result = aggregate_interference([])

    assert result["interferer_count"] == 0
    assert result["overlapping_count"] == 0
    assert result["total_interference_mw"] == 0
    assert result["total_interference_dbm"] is None
    assert result["contributions"] == []


def test_aggregate_single():
    result = aggregate_interference([
        {
            "ap_id": 1,
            "rssi": -50,
            "overlap_mhz": 20,
            "width_mhz": 20,
        },
    ])

    assert result["total_interference_dbm"] == (
        pytest.approx(-50)
    )

    assert result["contributions"][0][
        "contribution_percent"
    ] == pytest.approx(100)


def test_aggregate_equal_power():
    networks = [
        {
            "ap_id": i,
            "rssi": -50,
            "overlap_mhz": 20,
            "width_mhz": 20,
        }
        for i in range(2)
    ]

    result = aggregate_interference(networks)

    assert result["total_interference_dbm"] == (
        pytest.approx(-46.9897000434)
    )

    for item in result["contributions"]:
        assert item["contribution_percent"] == (
            pytest.approx(50)
        )


def test_aggregate_no_overlap():
    result = aggregate_interference([
        {
            "ap_id": 1,
            "rssi": -30,
            "overlap_mhz": 0,
            "width_mhz": 20,
        },
    ])

    assert result["overlapping_count"] == 0
    assert result["total_interference_mw"] == 0
    assert result["total_interference_dbm"] is None
    assert result["contributions"][0][
        "contribution_percent"
    ] == 0


def test_aggregate_multiple():
    networks = [
        {
            "ap_id": 2,
            "rssi": -53,
            "overlap_mhz": 10,
            "width_mhz": 20,
        },
        {
            "ap_id": 3,
            "rssi": -65,
            "overlap_mhz": 20,
            "width_mhz": 20,
        },
        {
            "ap_id": 4,
            "rssi": -72,
            "overlap_mhz": 5,
            "width_mhz": 20,
        },
    ]

    result = aggregate_interference(networks)

    assert result["overlapping_count"] == 3

    assert result["total_interference_dbm"] == (
        pytest.approx(-55.4699711698)
    )

    assert sum(
        item["contribution_percent"]
        for item in result["contributions"]
    ) == pytest.approx(100)


def test_aggregate_invalid_input():
    with pytest.raises(ValueError):
        aggregate_interference([
            {
                "ap_id": 1,
                "rssi": -50,
                "overlap_mhz": 30,
                "width_mhz": 20,
            },
        ])
