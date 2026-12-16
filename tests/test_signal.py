import pytest

from jun_wifi_lab.core.signal import (
    calculate_snr,
    dbm_to_mw,
    db_to_ratio,
)


def test_snr():
    assert calculate_snr(-40, -90) == 50


def test_weak_signal():
    assert calculate_snr(-85, -90) == 5


def test_dbm_zero():
    assert dbm_to_mw(0) == 1


def test_dbm_negative():
    assert dbm_to_mw(-30) == pytest.approx(0.001)


def test_power_ratio():
    assert db_to_ratio(50) == pytest.approx(100000)
