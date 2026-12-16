"""Nominal channel overlap classification."""

from .overlap import (
    get_frequency_range,
    calculate_overlap,
)


def classify_overlap(target, interferer):

    if target["band"] != interferer["band"]:
        return "no_overlap"

    a = get_frequency_range(target)
    b = get_frequency_range(interferer)

    if a is None or b is None:
        return "unsupported"

    overlap = calculate_overlap(a, b)

    if overlap <= 0:
        return "no_overlap"

    if target["channel"] == interferer["channel"]:
        return "co_primary"

    if overlap >= target["width_mhz"]:
        return "full_overlap"

    return "partial_overlap"
