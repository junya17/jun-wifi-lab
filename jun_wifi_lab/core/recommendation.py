"""Channel recommendation based on nominal overlap power."""

import math

from .channel import rank_channels


def recommend_channels(
    networks,
    channels=(1, 6, 11),
    band="2.4 GHz",
    width_mhz=20,
    exclude_ap_id=None,
):
    networks = list(networks)

    if exclude_ap_id is not None:
        if not any(
            ap["ap_id"] == exclude_ap_id
            and ap["band"] == band
            for ap in networks
        ):
            raise ValueError("Invalid excluded AP")

    result = rank_channels(
        networks=networks,
        channels=channels,
        band=band,
        width_mhz=width_mhz,
        exclude_ap_id=exclude_ap_id,
    )

    ranking = result["ranking"]
    best_power = ranking[0]["total_interference_mw"]

    for item in ranking:
        power = item["total_interference_mw"]

        if best_power > 0:
            ratio = power / best_power
            difference_db = 10 * math.log10(ratio)
        else:
            ratio = None
            difference_db = None

        item["power_ratio_to_best"] = ratio
        item["difference_from_best_db"] = difference_db

    eligible = [
        ap for ap in networks
        if ap["band"] == band
        and ap["ap_id"] != exclude_ap_id
    ]

    skipped = len(result["skipped_ap_ids"])
    analyzed = len(eligible) - skipped

    coverage = (
        analyzed / len(eligible) * 100
        if eligible else None
    )

    return {
        **result,
        "recommended_channels": (
            result["lowest_power_channels"]
            if eligible and skipped == 0 else []
        ),
        "coverage_percent": coverage,
        "eligible_ap_count": len(eligible),
        "analyzed_ap_count": analyzed,
        "model": "nominal_overlapping_power",
        "limitations": [
            "RSSI-based power estimation",
            "Actual airtime is not measured",
            "AP identity must be verified manually",
            "Throughput improvement is not guaranteed",
        ],
    }
