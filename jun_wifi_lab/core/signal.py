def calculate_snr(rssi: float, noise: float) -> float:
    return rssi - noise


def dbm_to_mw(dbm: float) -> float:
    return 10 ** (dbm / 10)


def db_to_ratio(db: float) -> float:
    return 10 ** (db / 10)
