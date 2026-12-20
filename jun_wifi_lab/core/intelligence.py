"""Channel intelligence and diagnostic reporting."""

import math

from .channel import analyze_channel
from .classification import classify_overlap
from .interference import mw_to_dbm


CATEGORIES = (
    "co_primary",
    "full_overlap",
    "partial_overlap",
)


def diagnose_channel(
    networks,
    channel,
    band="2.4 GHz",
    width_mhz=20,
    exclude_ap_id=None,
):
    """Build a classified channel diagnostic report."""

    networks = list(networks)

    result = analyze_channel(
        networks=networks,
        channel=channel,
        band=band,
        width_mhz=width_mhz,
        exclude_ap_id=exclude_ap_id,
    )

    target = {
        "channel": channel,
        "band": band,
        "width_mhz": width_mhz,
    }

    inventory = {
        ap["ap_id"]: ap
        for ap in networks
    }

    groups = {
        category: []
        for category in CATEGORIES
    }

    for contribution in result["contributions"]:

        ap = inventory[contribution["ap_id"]]

        category = classify_overlap(target, ap)

        contribution["classification"] = category

        groups[category].append(contribution)

    breakdown = {}

    total_mw = result["total_interference_mw"]

    for category, items in groups.items():

        power_mw = math.fsum(
            item["estimated_interference_mw"]
            for item in items
        )

        breakdown[category] = {
            "ap_count": len(items),
            "power_mw": power_mw,
            "power_dbm": mw_to_dbm(power_mw),
            "contribution_percent": (
                power_mw / total_mw * 100
                if total_mw > 0
                else 0
            ),
        }

    eligible = [
        ap for ap in networks
        if ap["band"] == band
        and ap["ap_id"] != exclude_ap_id
    ]

    eligible_count = len(eligible)
    skipped_count = len(result["skipped_ap_ids"])
    analyzed_count = eligible_count - skipped_count

    coverage = (
        analyzed_count / eligible_count * 100
        if eligible_count > 0
        else None
    )

    return {
        **result,
        "breakdown": breakdown,
        "coverage": {
            "eligible_ap_count": eligible_count,
            "analyzed_ap_count": analyzed_count,
            "skipped_ap_count": skipped_count,
            "coverage_percent": coverage,
        },
        "model": "nominal_overlapping_power",
    }
