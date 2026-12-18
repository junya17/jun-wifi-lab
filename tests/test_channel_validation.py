"""Regression tests for channel input validation."""

import pytest

from jun_wifi_lab.core.overlap import get_frequency_range


@pytest.mark.parametrize(
    "channel",
    [-1, 0, 999, 36.5, True, False, "36", None],
)
def test_invalid_5ghz_channel(channel):
    assert get_frequency_range({
        "band": "5 GHz",
        "channel": channel,
        "width_mhz": 20,
    }) is None


@pytest.mark.parametrize(
    "channel",
    [36, 40, 52, 100, 144, 149, 165],
)
def test_valid_5ghz_channel(channel):
    result = get_frequency_range({
        "band": "5 GHz",
        "channel": channel,
        "width_mhz": 20,
    })

    assert result is not None
    assert result["center_mhz"] == 5000 + 5 * channel


@pytest.mark.parametrize(
    "channel",
    [True, False, 1.5, "6", None],
)
def test_invalid_24ghz_channel(channel):
    assert get_frequency_range({
        "band": "2.4 GHz",
        "channel": channel,
        "width_mhz": 20,
    }) is None
