import CoreWLAN

from ..core.channel_decoder import (
    decode_secondary_offset,
)

BAND_MAP = {
    1: "2.4 GHz",
    2: "5 GHz",
    3: "6 GHz",
}

WIDTH_MAP = {
    1: 20,
    2: 40,
    3: 80,
    4: 160,
}


def scan_wifi():
    client = CoreWLAN.CWWiFiClient.sharedWiFiClient()
    interface = client.interface()

    if interface is None:
        raise RuntimeError("Wi-Fi interface not found")

    networks, error = (
        interface.scanForNetworksWithName_error_(
            None, None
        )
    )

    if error is not None:
        raise RuntimeError(str(error))

    if networks is None:
        raise RuntimeError("No scan results")

    results = []

    for network in sorted(
        networks,
        key=lambda n: n.rssiValue(),
        reverse=True,
    ):
        channel = network.wlanChannel()

        if channel is None:
            continue

        rssi = network.rssiValue()
        noise = network.noiseMeasurement()

        secondary_offset = None

        if (
            channel.channelBand() == 1
            and channel.channelWidth() == 2
        ):
            secondary_offset = decode_secondary_offset(
                str(channel)
            )

        results.append({
            "ap_id": len(results) + 1,
            "secondary_offset": secondary_offset,
            "rssi": rssi,
            "noise": noise,
            "snr": rssi - noise if noise != 0 else None,
            "channel": channel.channelNumber(),
            "band": BAND_MAP.get(
                channel.channelBand(), "Unknown"
            ),
            "width_mhz": WIDTH_MAP.get(
                channel.channelWidth()
            ),
        })

    return results
