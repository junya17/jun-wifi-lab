def classify(value, thresholds):
    if value is None:
        return "測定不可"

    for threshold, label in thresholds:
        if value >= threshold:
            return label

    return "非常に悪い"


def evaluate_quality(raw: dict) -> dict:
    rssi = raw.get("rssi")
    noise = raw.get("noise")
    rate = raw.get("tx_rate")
    cca = raw.get("cca")

    snr = (
        rssi - noise
        if rssi is not None and noise is not None
        else None
    )

    return {
        "signal": classify(rssi, [
            (-50, "非常に強い"),
            (-60, "強い"),
            (-70, "普通"),
            (-80, "弱い"),
            (float("-inf"), "非常に弱い"),
        ]),

        "speed": classify(rate, [
            (800, "非常に高速"),
            (300, "高速"),
            (100, "普通"),
            (30, "低速"),
            (0, "非常に低速"),
        ]),

        "snr": classify(snr, [
            (40, "非常に良好"),
            (25, "良好"),
            (15, "普通"),
            (10, "不安定になりやすい"),
            (float("-inf"), "非常に悪い"),
        ]),

        "congestion": classify(cca, [
            (80, "非常に混雑"),
            (60, "混雑"),
            (30, "やや混雑"),
            (0, "空いている"),
        ]),
    }
