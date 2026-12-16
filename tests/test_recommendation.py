import pytest

from jun_wifi_lab.core.recommendation import recommend_channels


def ap(ap_id=1, channel=1, rssi=-50,
       width=20, band="2.4 GHz"):
    return {
        "ap_id": ap_id,
        "channel": channel,
        "rssi": rssi,
        "width_mhz": width,
        "band": band,
    }


def test_recommended_channel():
    networks = [
        ap(1, 1, -40),
        ap(2, 6, -60),
        ap(3, 11, -80),
    ]

    result = recommend_channels(networks)

    assert result["recommended_channels"] == [11]


def test_ranking_order():
    networks = [
        ap(1, 1, -40),
        ap(2, 6, -60),
        ap(3, 11, -80),
    ]

    result = recommend_channels(networks)

    assert [
        item["channel"]
        for item in result["ranking"]
    ] == [11, 6, 1]


def test_power_ratio():
    networks = [
        ap(1, 1, -50),
        ap(2, 6, -60),
    ]

    result = recommend_channels(
        networks, channels=(1, 6)
    )

    assert result["ranking"][0][
        "power_ratio_to_best"
    ] == pytest.approx(1)

    assert result["ranking"][1][
        "power_ratio_to_best"
    ] == pytest.approx(10)


def test_difference_db():
    networks = [
        ap(1, 1, -50),
        ap(2, 6, -60),
    ]

    result = recommend_channels(
        networks, channels=(1, 6)
    )

    assert result["ranking"][1][
        "difference_from_best_db"
    ] == pytest.approx(10)


def test_empty_networks():
    result = recommend_channels([])

    assert result["recommended_channels"] == []
    assert result["coverage_percent"] is None


def test_incomplete_coverage():
    networks = [
        ap(1, 1),
        ap(2, 3, width=40),
    ]

    result = recommend_channels(networks)

    assert result["coverage_percent"] == 50
    assert result["recommended_channels"] == []


def test_complete_coverage():
    result = recommend_channels([ap()])

    assert result["coverage_percent"] == 100


def test_exclude_own_ap():
    networks = [
        ap(1, 1, -30),
        ap(2, 1, -80),
        ap(3, 6, -60),
        ap(4, 11, -70),
    ]

    result = recommend_channels(
        networks, exclude_ap_id=1
    )

    assert result["recommended_channels"] == [1]
    assert result["eligible_ap_count"] == 3


def test_invalid_excluded_ap():
    with pytest.raises(ValueError):
        recommend_channels([ap()], exclude_ap_id=99)


def test_excluded_ap_wrong_band():
    networks = [
        ap(1, 36, band="5 GHz"),
    ]

    with pytest.raises(ValueError):
        recommend_channels(networks, exclude_ap_id=1)


def test_zero_power():
    result = recommend_channels([ap(channel=1)])

    assert result["recommended_channels"] == [6, 11]

    for item in result["ranking"]:
        assert item["power_ratio_to_best"] is None
        assert item["difference_from_best_db"] is None


def test_equal_power():
    networks = [
        ap(1, 1, -60),
        ap(2, 6, -60),
        ap(3, 11, -60),
    ]

    result = recommend_channels(networks)

    assert result["recommended_channels"] == [1, 6, 11]


def test_model_identifier():
    result = recommend_channels([ap()])

    assert result["model"] == "nominal_overlapping_power"
    assert result["limitations"]


def test_all_networks_excluded():
    result = recommend_channels(
        [ap()], exclude_ap_id=1
    )

    assert result["recommended_channels"] == []
    assert result["coverage_percent"] is None
