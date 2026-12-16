import re

SPEED_OF_LIGHT = 299_792_458


def channel_to_frequency(band: str, channel: int) -> int:
    if band == "2g":
        if channel == 14:
            return 2484
        if 1 <= channel <= 13:
            return 2407 + channel * 5

    elif band == "5g":
        if 36 <= channel <= 177:
            return 5000 + channel * 5

    elif band == "6g":
        if channel == 2:
            return 5935
        if 1 <= channel <= 233:
            return 5950 + channel * 5

    raise ValueError("Unsupported band or channel")


def calculate_wavelength(frequency_mhz: float) -> float:
    if frequency_mhz <= 0:
        raise ValueError("Frequency must be positive")

    return SPEED_OF_LIGHT / (frequency_mhz * 1_000_000)


def parse_channel(value: str) -> dict:
    match = re.fullmatch(
        r"(2g|5g|6g)(\d+)/(\d+)",
        value.strip(),
    )

    if not match:
        raise ValueError("Invalid channel format")

    band, channel, width = match.groups()

    channel = int(channel)
    width = int(width)

    frequency = channel_to_frequency(band, channel)
    wavelength = calculate_wavelength(frequency)

    return {
        "band": band,
        "primary_channel": channel,
        "channel_width_mhz": width,
        "primary_frequency_mhz": frequency,
        "wavelength_cm": round(wavelength * 100, 4),
    }
