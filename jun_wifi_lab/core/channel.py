"""Channel interference estimation."""

from .overlap import (
    get_frequency_range,
    calculate_overlap,
)

from .interference import aggregate_interference


def analyze_channel(
    networks,
    channel,
    band="2.4 GHz",
    width_mhz=20,
    exclude_ap_id=None,
):
    """Estimate overlapping power for a candidate channel."""

    target = {
        "band": band,
        "channel": channel,
        "width_mhz": width_mhz,
    }

    target_range = get_frequency_range(target)

    if target_range is None:
        raise ValueError("Unsupported target channel")

    interferers = []
    skipped_ap_ids = []

    for ap in networks:

        if ap["band"] != band:
            continue

        if ap["ap_id"] == exclude_ap_id:
            continue

        ap_range = get_frequency_range(ap)

        if ap_range is None:
            skipped_ap_ids.append(ap["ap_id"])
            continue

        overlap = calculate_overlap(
            target_range,
            ap_range,
        )

        if overlap <= 0:
            continue

        interferers.append({
            "ap_id": ap["ap_id"],
            "rssi": ap["rssi"],
            "overlap_mhz": overlap,
            "width_mhz": ap["width_mhz"],
        })

    result = aggregate_interference(interferers)

    return {
        "channel": channel,
        "band": band,
        "width_mhz": width_mhz,
        "frequency_range": target_range,
        "skipped_ap_ids": skipped_ap_ids,
        "excluded_ap_id": exclude_ap_id,
        **result,
    }


def rank_channels(
    networks,
    channels=(1, 6, 11),
    band="2.4 GHz",
    width_mhz=20,
    exclude_ap_id=None,
):
    """Rank channels by nominal overlapping power."""

    networks = list(networks)
    channels = tuple(dict.fromkeys(channels))

    if not channels:
        raise ValueError("No candidate channels")

    results = [
        analyze_channel(
            networks=networks,
            channel=channel,
            band=band,
            width_mhz=width_mhz,
            exclude_ap_id=exclude_ap_id,
        )
        for channel in channels
    ]

    results.sort(
        key=lambda item: (
            item["total_interference_mw"],
            item["channel"],
        )
    )

    worst_power = max(
        item["total_interference_mw"]
        for item in results
    )

    for rank, item in enumerate(results, start=1):

        item["rank"] = rank

        item["relative_power_percent"] = (
            item["total_interference_mw"]
            / worst_power * 100
            if worst_power > 0
            else 0
        )

    best_power = results[0]["total_interference_mw"]

    best_channels = [
        item["channel"]
        for item in results
        if item["total_interference_mw"] == best_power
    ]

    skipped = sorted({
        ap_id
        for item in results
        for ap_id in item["skipped_ap_ids"]
    })

    return {
        "band": band,
        "width_mhz": width_mhz,
        "candidate_count": len(results),
        "lowest_power_channels": best_channels,
        "skipped_ap_ids": skipped,
        "excluded_ap_id": exclude_ap_id,
        "ranking": results,
    }
