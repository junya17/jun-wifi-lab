"""Unprivileged macOS Wi-Fi signal collector."""


def collect_wifi():
    import CoreWLAN

    client = CoreWLAN.CWWiFiClient.sharedWiFiClient()
    interface = client.interface()

    if interface is None:
        raise RuntimeError("Wi-Fi interface not found")

    if not interface.powerOn():
        raise RuntimeError("Wi-Fi is disabled")

    channel = interface.wlanChannel()

    if channel is None:
        raise RuntimeError("Wi-Fi channel unavailable")

    rssi = int(interface.rssiValue())
    noise = int(interface.noiseMeasurement())

    if not -150 <= rssi < 0:
        raise RuntimeError("Invalid RSSI measurement")

    if not -150 <= noise < 0:
        raise RuntimeError("Invalid noise measurement")

    return {
        "interface": str(interface.interfaceName()),
        "rssi": rssi,
        "noise": noise,
        "snr": rssi - noise,
        "tx_rate": float(interface.transmitRate()),
        "channel_number": int(channel.channelNumber()),
        "channel_width_raw": int(channel.channelWidth()),
        "channel_band_raw": int(channel.channelBand()),
        "phy_mode_raw": int(interface.activePHYMode()),
        "source": "corewlan",
    }
