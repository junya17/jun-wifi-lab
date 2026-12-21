"""Collect and persist Wi-Fi signal measurements."""

from jun_wifi_lab.collectors.corewlan import collect_wifi
from jun_wifi_lab.storage.history import HistoryStore


def record_measurement(store: HistoryStore):
    raw = collect_wifi()

    rssi = raw.get("rssi")
    noise = raw.get("noise")

    if rssi is None and noise is None:
        raise RuntimeError("No signal data available")

    record_id = store.save(
        rssi=rssi,
        noise=noise,
    )

    return {
        "id": record_id,
        "rssi": rssi,
        "noise": noise,
        "snr": (
            rssi - noise
            if rssi is not None and noise is not None
            else None
        ),
    }
