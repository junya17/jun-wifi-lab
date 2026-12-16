import subprocess
import re


def collect_wifi() -> dict:
    result = subprocess.run(
        ["sudo", "wdutil", "info"],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )

    output = result.stdout

    wifi = re.search(
        r"^WIFI\s*$([\s\S]*?)(?=^BLUETOOTH\s*$|\Z)",
        output,
        re.MULTILINE,
    )

    if not wifi:
        raise RuntimeError("Wi-Fi section not found")

    fields = {
        "rssi": ("RSSI", int),
        "noise": ("Noise", int),
        "cca": ("CCA", int),
        "tx_rate": ("Tx Rate", float),
        "phy_mode": ("PHY Mode", str),
        "mcs": ("MCS Index", int),
        "guard_interval": ("Guard Interval", int),
        "nss": ("NSS", int),
        "channel": ("Channel", str),
        "security": ("Security", str),
    }

    data = {}

    for key, (label, converter) in fields.items():
        match = re.search(
            rf"^\s*{re.escape(label)}[ \t]*:[ \t]*([^\r\n]+)",
            wifi.group(1),
            re.MULTILINE,
        )

        if not match:
            data[key] = None
            continue

        value = match.group(1).strip()

        try:
            data[key] = (
                value if converter is str
                else converter(value.split()[0])
            )
        except ValueError:
            data[key] = None

    return data
