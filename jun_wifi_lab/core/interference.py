"""Nominal overlapping-channel power estimation."""

import math

from .signal import dbm_to_mw


def mw_to_dbm(power_mw):
    """Convert milliwatts to dBm."""

    if not math.isfinite(power_mw) or power_mw < 0:
        raise ValueError("Invalid power")

    if power_mw == 0:
        return None

    return 10 * math.log10(power_mw)


def estimate_interference(
    rssi_dbm,
    overlap_mhz,
    interferer_width_mhz,
):
    """Estimate received power within overlapping bandwidth."""

    # Validate RSSI before performing power conversion.
    if type(rssi_dbm) not in (int, float):
        raise ValueError("RSSI must be a number")

    if not -150 <= rssi_dbm <= 0:
        raise ValueError("RSSI must be between -150 and 0 dBm")


    if not all(math.isfinite(v) for v in (
        rssi_dbm,
        overlap_mhz,
        interferer_width_mhz,
    )):
        raise ValueError("Inputs must be finite")

    if interferer_width_mhz <= 0:
        raise ValueError("Invalid channel width")

    if not 0 <= overlap_mhz <= interferer_width_mhz:
        raise ValueError("Invalid overlap")

    power_mw = dbm_to_mw(rssi_dbm)

    overlap_ratio = overlap_mhz / interferer_width_mhz

    interference_mw = power_mw * overlap_ratio

    interference_dbm = mw_to_dbm(interference_mw)

    return {
        "rssi_dbm": rssi_dbm,
        "overlap_mhz": overlap_mhz,
        "interferer_width_mhz": interferer_width_mhz,
        "overlap_ratio": overlap_ratio,
        "received_power_mw": power_mw,
        "estimated_interference_mw": interference_mw,
        "estimated_interference_dbm": interference_dbm,
    }


def aggregate_interference(interferers):
    """Sum nominal overlapping-channel received powers."""

    contributions = []

    for ap in interferers:
        result = estimate_interference(
            rssi_dbm=ap["rssi"],
            overlap_mhz=ap["overlap_mhz"],
            interferer_width_mhz=ap["width_mhz"],
        )

        contributions.append({
            "ap_id": ap["ap_id"],
            **result,
        })

    total_mw = math.fsum(
        item["estimated_interference_mw"]
        for item in contributions
    )

    for item in contributions:
        item["contribution_percent"] = (
            item["estimated_interference_mw"]
            / total_mw * 100
            if total_mw > 0
            else 0
        )

    return {
        "interferer_count": len(contributions),
        "overlapping_count": sum(
            item["overlap_mhz"] > 0
            for item in contributions
        ),
        "total_interference_mw": total_mw,
        "total_interference_dbm": mw_to_dbm(total_mw),
        "contributions": contributions,
    }
