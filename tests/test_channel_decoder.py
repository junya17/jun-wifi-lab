import pytest

from jun_wifi_lab.core.channel_decoder import (
    decode_secondary_offset,
    resolve_24ghz_40mhz,
)


@pytest.mark.parametrize(
    "description, expected",
    [
        ("channelWidth={40MHz(+1)}", 1),
        ("channelWidth={40MHz(-1)}", -1),
        ("channelWidth={20MHz}", None),
        ("channelWidth={80MHz}", None),
        ("channelWidth={40MHz}", None),
        ("channelWidth={40MHz(+2)}", None),
        ("", None),
    ],
)
def test_decode_secondary_offset(description, expected):
    assert decode_secondary_offset(description) == expected


def test_ht40_above():
    result = resolve_24ghz_40mhz(3, 1)

    assert result["primary_channel"] == 3
    assert result["secondary_channel"] == 7
    assert result["center_mhz"] == 2432
    assert result["lower_mhz"] == 2412
    assert result["upper_mhz"] == 2452


def test_ht40_below():
    result = resolve_24ghz_40mhz(11, -1)

    assert result["primary_channel"] == 11
    assert result["secondary_channel"] == 7
    assert result["center_mhz"] == 2452
    assert result["lower_mhz"] == 2432
    assert result["upper_mhz"] == 2472


@pytest.mark.parametrize(
    "channel, offset",
    [
        (13, 1),
        (1, -1),
        (0, 1),
        (14, -1),
        (3, None),
        (3, 0),
        (3, 2),
    ],
)
def test_invalid_ht40(channel, offset):
    assert resolve_24ghz_40mhz(channel, offset) is None


@pytest.mark.parametrize(
    "channel, offset",
    [
        (1, 1),
        (9, 1),
        (5, -1),
        (13, -1),
    ],
)
def test_valid_boundaries(channel, offset):
    result = resolve_24ghz_40mhz(channel, offset)

    assert result is not None
    assert result["upper_mhz"] - result["lower_mhz"] == 40
