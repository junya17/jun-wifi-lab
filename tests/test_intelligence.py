import pytest

from jun_wifi_lab.core.intelligence import diagnose_channel


def ap(ap_id=1, channel=1, rssi=-50,
       width=20, band="2.4 GHz"):
    return {
        "ap_id": ap_id,
        "channel": channel,
        "rssi": rssi,
        "width_mhz": width,
        "band": band,
    }


def test_empty_networks():
    result = diagnose_channel([], 1)
    assert result["total_interference_mw"] == 0
    assert result["total_interference_dbm"] is None


def test_co_primary():
    result = diagnose_channel([ap()], 1)
    assert result["breakdown"]["co_primary"]["ap_count"] == 1


def test_partial_overlap():
    result = diagnose_channel([ap(channel=3)], 1)
    assert result["breakdown"]["partial_overlap"]["ap_count"] == 1


def test_full_overlap():
    network = ap(channel=3, width=40)
    network["secondary_offset"] = 1

    result = diagnose_channel([network], 6)
    assert result["breakdown"]["full_overlap"]["ap_count"] == 1


def test_power_conservation():
    networks = [
        ap(1, 1, -50),
        ap(2, 3, -60),
    ]

    result = diagnose_channel(networks, 1)

    total = sum(
        item["power_mw"]
        for item in result["breakdown"].values()
    )

    assert total == pytest.approx(
        result["total_interference_mw"],
        rel=1e-9,
        abs=0,
    )


def test_percentage_conservation():
    result = diagnose_channel(
        [ap(1, 1), ap(2, 3)], 1
    )

    total = sum(
        item["contribution_percent"]
        for item in result["breakdown"].values()
    )

    assert total == pytest.approx(100)


def test_unsupported_coverage():
    networks = [
        ap(1, 1),
        ap(2, 3, width=40),
    ]

    result = diagnose_channel(networks, 1)

    assert result["coverage"]["eligible_ap_count"] == 2
    assert result["coverage"]["analyzed_ap_count"] == 1
    assert result["coverage"]["coverage_percent"] == 50


def test_exclude_own_ap():
    networks = [
        ap(1, 1, -30),
        ap(2, 1, -60),
    ]

    result = diagnose_channel(
        networks, 1, exclude_ap_id=1
    )

    assert result["interferer_count"] == 1
    assert result["total_interference_dbm"] == pytest.approx(-60)


def test_other_band():
    result = diagnose_channel(
        [ap(channel=36, band="5 GHz")], 1
    )

    assert result["coverage"]["eligible_ap_count"] == 0
    assert result["total_interference_mw"] == 0


def test_no_overlap_coverage():
    result = diagnose_channel([ap(channel=11)], 1)

    assert result["coverage"]["coverage_percent"] == 100
    assert result["total_interference_mw"] == 0


def test_contribution_classification():
    result = diagnose_channel([ap(channel=3)], 1)

    assert (
        result["contributions"][0]["classification"]
        == "partial_overlap"
    )


def test_model_identifier():
    result = diagnose_channel([], 1)
    assert result["model"] == "nominal_overlapping_power"
