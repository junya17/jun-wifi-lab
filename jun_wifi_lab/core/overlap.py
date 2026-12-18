from itertools import combinations

from .channel_decoder import (
    resolve_24ghz_40mhz,
)


BLOCKS_5GHZ_80 = [
    (36, 40, 44, 48),
    (52, 56, 60, 64),
    (100, 104, 108, 112),
    (116, 120, 124, 128),
    (132, 136, 140, 144),
    (149, 153, 157, 161),
]


# Supported nominal 5 GHz channels.
# This is not a regulatory-domain validation.
CHANNELS_5GHZ_20 = frozenset(
    channel
    for block in BLOCKS_5GHZ_80
    for channel in block
) | frozenset({165})


def get_frequency_range(ap):
    band = ap["band"]
    channel = ap["channel"]
    width = ap["width_mhz"]

    if type(channel) is not int:
        return None

    if band == "2.4 GHz" and width == 20:
        if not 1 <= channel <= 14:
            return None

        center = (
            2484 if channel == 14
            else 2407 + 5 * channel
        )

    elif band == "2.4 GHz" and width == 40:

        resolved = resolve_24ghz_40mhz(
            channel,
            ap.get("secondary_offset"),
        )

        if resolved is None:
            return None

        center = resolved["center_mhz"]

    elif band == "5 GHz" and width == 20:
        if channel not in CHANNELS_5GHZ_20:
            return None

        center = 5000 + 5 * channel

    elif band == "5 GHz" and width == 80:
        block = next(
            (
                b for b in BLOCKS_5GHZ_80
                if channel in b
            ),
            None,
        )

        if block is None:
            return None

        center = 5000 + 5 * (
            sum(block) / len(block)
        )

    else:
        return None

    return {
        "center_mhz": center,
        "lower_mhz": center - width / 2,
        "upper_mhz": center + width / 2,
    }


def calculate_overlap(a, b):
    return max(
        0,
        min(a["upper_mhz"], b["upper_mhz"])
        - max(a["lower_mhz"], b["lower_mhz"]),
    )


def analyze_overlap(networks):
    analyzed = []
    skipped = []
    overlaps = []

    for ap in networks:
        frequency = get_frequency_range(ap)

        if frequency is None:
            skipped.append(ap["ap_id"])
            continue

        analyzed.append({
            **ap,
            **frequency,
        })

    for a, b in combinations(analyzed, 2):
        if a["band"] != b["band"]:
            continue

        overlap = calculate_overlap(a, b)

        if overlap > 0:
            overlaps.append({
                "ap_a": a["ap_id"],
                "ap_b": b["ap_id"],
                "overlap_mhz": overlap,
                "overlap_a_percent": round(
                    overlap / a["width_mhz"] * 100, 2
                ),
                "overlap_b_percent": round(
                    overlap / b["width_mhz"] * 100, 2
                ),
            })

    return {
        "networks": analyzed,
        "overlaps": overlaps,
        "skipped_ap_ids": skipped,
    }
