import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from jun_wifi_lab.collectors.corewlan import collect_wifi


@pytest.fixture
def interface(monkeypatch):
    iface = MagicMock()

    iface.interfaceName.return_value = "en0"
    iface.powerOn.return_value = True
    iface.rssiValue.return_value = -37
    iface.noiseMeasurement.return_value = -89
    iface.transmitRate.return_value = 1200.0
    iface.activePHYMode.return_value = 6

    channel = MagicMock()
    channel.channelNumber.return_value = 36
    channel.channelWidth.return_value = 3
    channel.channelBand.return_value = 2

    iface.wlanChannel.return_value = channel

    client = MagicMock()
    client.interface.return_value = iface

    framework = SimpleNamespace(
        CWWiFiClient=SimpleNamespace(
            sharedWiFiClient=lambda: client
        )
    )

    monkeypatch.setitem(sys.modules, "CoreWLAN", framework)

    return iface, client


def test_collect_wifi(interface):
    result = collect_wifi()

    assert result["rssi"] == -37
    assert result["noise"] == -89
    assert result["snr"] == 52
    assert result["tx_rate"] == 1200.0
    assert result["channel_number"] == 36
    assert result["source"] == "corewlan"


def test_no_interface(interface):
    iface, client = interface
    client.interface.return_value = None

    with pytest.raises(RuntimeError):
        collect_wifi()


def test_wifi_disabled(interface):
    iface, client = interface
    iface.powerOn.return_value = False

    with pytest.raises(RuntimeError):
        collect_wifi()


def test_no_channel(interface):
    iface, client = interface
    iface.wlanChannel.return_value = None

    with pytest.raises(RuntimeError):
        collect_wifi()


@pytest.mark.parametrize("value", [0, 999, -151])
def test_invalid_rssi(interface, value):
    iface, client = interface
    iface.rssiValue.return_value = value

    with pytest.raises(RuntimeError):
        collect_wifi()


@pytest.mark.parametrize("value", [0, 999, -151])
def test_invalid_noise(interface, value):
    iface, client = interface
    iface.noiseMeasurement.return_value = value

    with pytest.raises(RuntimeError):
        collect_wifi()
