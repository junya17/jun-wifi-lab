"""Experimental CoreWLAN channel description decoder."""

import re


def decode_secondary_offset(description):
    """Extract an observed 40 MHz secondary offset."""

    match = re.search(
        r"channelWidth=\{40MHz\(([+-]1)\)\}",
        description,
    )

    if match is None:
        return None

    return int(match.group(1))


def resolve_24ghz_40mhz(primary_channel, offset):
    """Resolve nominal HT40 frequency boundaries."""

    if offset not in (-1, 1):
        return None

    secondary_channel = primary_channel + offset * 4

    if not 1 <= primary_channel <= 13:
        return None

    if not 1 <= secondary_channel <= 13:
        return None

    primary_mhz = 2407 + primary_channel * 5
    secondary_mhz = 2407 + secondary_channel * 5

    center_mhz = (primary_mhz + secondary_mhz) / 2

    return {
        "primary_channel": primary_channel,
        "secondary_channel": secondary_channel,
        "secondary_offset": offset,
        "center_mhz": center_mhz,
        "lower_mhz": center_mhz - 20,
        "upper_mhz": center_mhz + 20,
    }
