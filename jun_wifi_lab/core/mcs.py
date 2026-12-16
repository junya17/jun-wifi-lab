MCS_TABLE = {
    0: ("BPSK", 1, 1/2),
    1: ("QPSK", 2, 1/2),
    2: ("QPSK", 2, 3/4),
    3: ("16-QAM", 4, 1/2),
    4: ("16-QAM", 4, 3/4),
    5: ("64-QAM", 6, 2/3),
    6: ("64-QAM", 6, 3/4),
    7: ("64-QAM", 6, 5/6),
    8: ("256-QAM", 8, 3/4),
    9: ("256-QAM", 8, 5/6),
    10: ("1024-QAM", 10, 3/4),
    11: ("1024-QAM", 10, 5/6),
}

DATA_SUBCARRIERS = {
    20: 234,
    40: 468,
    80: 980,
    160: 1960,
}


def calculate_phy_rate(
    mcs: int,
    width: int,
    nss: int,
    guard_interval_ns: int = 800,
) -> dict:

    if mcs not in MCS_TABLE:
        raise ValueError("Invalid MCS")

    if width not in DATA_SUBCARRIERS:
        raise ValueError("Invalid channel width")

    if not 1 <= nss <= 8:
        raise ValueError("Invalid spatial streams")

    if guard_interval_ns not in (800, 1600, 3200):
        raise ValueError("Invalid guard interval")

    modulation, bits, coding_rate = MCS_TABLE[mcs]

    subcarriers = DATA_SUBCARRIERS[width]

    symbol_time = 12.8 + guard_interval_ns / 1000

    bits_per_symbol = (
        subcarriers
        * bits
        * coding_rate
        * nss
    )

    phy_rate = bits_per_symbol / symbol_time

    return {
        "mcs": mcs,
        "modulation": modulation,
        "bits_per_subcarrier": bits,
        "coding_rate": coding_rate,
        "data_subcarriers": subcarriers,
        "spatial_streams": nss,
        "symbol_time_us": symbol_time,
        "bits_per_symbol": bits_per_symbol,
        "phy_rate_mbps": round(phy_rate, 2),
    }
