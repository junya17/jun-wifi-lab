import pytest

from jun_wifi_lab.core.mcs import calculate_phy_rate


@pytest.mark.parametrize("mcs,expected", [
    (8, 864.71),
    (9, 960.78),
    (10, 1080.88),
    (11, 1200.98),
])
def test_phy_rate(mcs, expected):
    result = calculate_phy_rate(mcs, 80, 2, 800)
    assert result["phy_rate_mbps"] == pytest.approx(
        expected, abs=0.01
    )


@pytest.mark.parametrize("args", [
    (12, 80, 2, 800),
    (9, 50, 2, 800),
    (9, 80, 0, 800),
    (9, 80, 2, 400),
])
def test_invalid_parameters(args):
    with pytest.raises(ValueError):
        calculate_phy_rate(*args)
