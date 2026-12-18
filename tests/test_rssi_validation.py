"""Regression tests for RSSI input validation."""

import pytest

from jun_wifi_lab.core.interference import estimate_interference


@pytest.mark.parametrize(
    "rssi",
    [
        -10000,
        10000,
        -151,
        1,
        float("nan"),
        float("inf"),
        float("-inf"),
        True,
        False,
        "−50",
        None,
    ],
)
def test_invalid_rssi(rssi):
    with pytest.raises(ValueError):
        estimate_interference(rssi, 20, 20)


@pytest.mark.parametrize(
    "rssi",
    [-150, -100, -90, -50.5, -30, 0],
)
def test_valid_rssi(rssi):
    result = estimate_interference(rssi, 20, 20)

    assert result["estimated_interference_mw"] == pytest.approx(
        10 ** (rssi / 10)
    )
