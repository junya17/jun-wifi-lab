from fastapi.testclient import TestClient
from unittest.mock import patch

from jun_wifi_lab.web.app import app, measurement_lock


client = TestClient(app)

MOCK_NETWORKS = [
    {
        "ap_id": 1,
        "rssi": -35,
        "noise": -90,
        "snr": 55,
        "channel": 1,
        "band": "2.4 GHz",
        "width_mhz": 20,
    },
    {
        "ap_id": 2,
        "rssi": -56,
        "noise": -90,
        "snr": 34,
        "channel": 3,
        "band": "2.4 GHz",
        "width_mhz": 20,
    },
]


def test_scan_success():
    with patch(
        "jun_wifi_lab.web.app.scan_wifi",
        return_value=MOCK_NETWORKS,
    ):
        response = client.post("/api/scan")

    assert response.status_code == 200

    data = response.json()

    assert data["summary"]["detected"] == 2
    assert data["summary"]["analyzed"] == 2
    assert data["summary"]["overlap_pairs"] == 1
    assert data["overlaps"][0]["overlap_mhz"] == 10


def test_scan_empty():
    with patch(
        "jun_wifi_lab.web.app.scan_wifi",
        return_value=[],
    ):
        response = client.post("/api/scan")

    assert response.status_code == 200
    assert response.json()["summary"]["detected"] == 0


def test_scan_failure():
    with patch(
        "jun_wifi_lab.web.app.scan_wifi",
        side_effect=RuntimeError("Scan failed"),
    ):
        response = client.post("/api/scan")

    assert response.status_code == 503
    assert not measurement_lock.locked()


def test_scan_busy():
    measurement_lock.acquire()

    try:
        response = client.post("/api/scan")
        assert response.status_code == 409

    finally:
        measurement_lock.release()


def test_scanner_page():
    response = client.get("/scanner")

    assert response.status_code == 200
    assert "Wireless Environment Scanner" in response.text


def test_dashboard_navigation():
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert 'href="/scanner"' in response.text
