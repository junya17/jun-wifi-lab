from datetime import datetime, timezone

from jun_wifi_lab.collectors.macos import collect_wifi
from jun_wifi_lab.core.signal import (
    calculate_snr,
    dbm_to_mw,
    db_to_ratio,
)
from jun_wifi_lab.core.frequency import parse_channel
from jun_wifi_lab.core.mcs import calculate_phy_rate


def analyze_wifi() -> dict:
    raw = collect_wifi()

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "raw": raw,
        "signal": {},
        "frequency": {},
        "phy": {},
        "comparison": {},
        "warnings": [],
    }

    # Signal analysis
    rssi = raw.get("rssi")
    noise = raw.get("noise")

    if rssi is not None and noise is not None:
        snr = calculate_snr(rssi, noise)

        report["signal"] = {
            "rssi_dbm": rssi,
            "noise_dbm": noise,
            "snr_db": snr,
            "signal_power_mw": dbm_to_mw(rssi),
            "noise_power_mw": dbm_to_mw(noise),
            "power_ratio": db_to_ratio(snr),
        }
    else:
        report["warnings"].append("Signal data unavailable")

    # Frequency analysis
    if raw.get("channel"):
        try:
            report["frequency"] = parse_channel(
                raw["channel"]
            )
        except ValueError as exc:
            report["warnings"].append(str(exc))

    # PHY analysis
    if raw.get("phy_mode") == "11ax":
        try:
            report["phy"] = calculate_phy_rate(
                mcs=raw["mcs"],
                width=report["frequency"]["channel_width_mhz"],
                nss=raw["nss"],
                guard_interval_ns=raw["guard_interval"],
            )
        except (ValueError, TypeError, KeyError) as exc:
            report["warnings"].append(str(exc))
    else:
        report["warnings"].append("Unsupported PHY mode")

    # Rate comparison
    theoretical = report["phy"].get("phy_rate_mbps")
    reported = raw.get("tx_rate")

    if theoretical and reported is not None:
        difference = reported - theoretical

        report["comparison"] = {
            "reported_rate_mbps": reported,
            "theoretical_rate_mbps": theoretical,
            "difference_mbps": round(difference, 2),
            "difference_percent": round(
                difference / theoretical * 100, 2
            ),
        }

    return report
