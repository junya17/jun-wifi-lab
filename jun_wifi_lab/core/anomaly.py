"""Rule-based Wi-Fi anomaly detection engine."""

from datetime import datetime


SIGNAL_DROP_DB = 10
SIGNAL_RECOVERY_DB = 10
LOW_SIGNAL_DBM = -70
LOW_SNR_DB = 20
NOISE_SPIKE_DB = 10
MAX_GAP_SECONDS = 45


def detect_anomalies(measurements):
    """Analyze stored measurements in chronological order."""

    rows = sorted(
        measurements,
        key=lambda row: (
            datetime.fromisoformat(row["timestamp"]),
            row["id"],
        ),
    )

    events = []
    previous = None

    def emit(row, event_type, severity, value, unit):
        events.append({
            "sample_id": row["id"],
            "timestamp": row["timestamp"],
            "type": event_type,
            "severity": severity,
            "value": value,
            "unit": unit,
        })

    for row in rows:
        rssi = row.get("rssi")
        noise = row.get("noise")
        snr = row.get("snr")

        if rssi is not None and rssi <= LOW_SIGNAL_DBM:
            emit(
                row, "LOW_SIGNAL",
                "warning", rssi, "dBm"
            )

        if snr is not None and snr <= LOW_SNR_DB:
            emit(
                row, "LOW_SNR",
                "warning", snr, "dB"
            )

        if previous is not None:
            elapsed = (
                datetime.fromisoformat(row["timestamp"])
                - datetime.fromisoformat(
                    previous["timestamp"]
                )
            ).total_seconds()

            if elapsed > MAX_GAP_SECONDS:
                emit(
                    row, "DATA_GAP",
                    "info", round(elapsed, 2), "s"
                )

            elif elapsed > 0:
                previous_rssi = previous.get("rssi")
                previous_noise = previous.get("noise")

                if (
                    rssi is not None
                    and previous_rssi is not None
                ):
                    delta = rssi - previous_rssi

                    if delta <= -SIGNAL_DROP_DB:
                        emit(
                            row, "SIGNAL_DROP",
                            "warning", delta, "dB"
                        )

                    elif delta >= SIGNAL_RECOVERY_DB:
                        emit(
                            row, "SIGNAL_RECOVERY",
                            "info", delta, "dB"
                        )

                if (
                    noise is not None
                    and previous_noise is not None
                ):
                    delta = noise - previous_noise

                    if delta >= NOISE_SPIKE_DB:
                        emit(
                            row, "NOISE_SPIKE",
                            "warning", delta, "dB"
                        )

        previous = row

    return events
