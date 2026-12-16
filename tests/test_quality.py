from jun_wifi_lab.core.quality import evaluate_quality


def test_excellent_wifi():
    result = evaluate_quality({
        "rssi": -40,
        "noise": -90,
        "tx_rate": 960,
        "cca": 5,
    })

    assert result["signal"] == "非常に強い"
    assert result["speed"] == "非常に高速"
    assert result["snr"] == "非常に良好"
    assert result["congestion"] == "空いている"


def test_poor_wifi():
    result = evaluate_quality({
        "rssi": -85,
        "noise": -90,
        "tx_rate": 10,
        "cca": 90,
    })

    assert result["signal"] == "非常に弱い"
    assert result["speed"] == "非常に低速"
    assert result["snr"] == "非常に悪い"
    assert result["congestion"] == "非常に混雑"


def test_missing_data():
    result = evaluate_quality({})

    assert all(
        value == "測定不可"
        for value in result.values()
    )
