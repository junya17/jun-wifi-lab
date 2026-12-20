from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from jun_wifi_lab.web.app import (
    app,
    snapshot_manager,
    measurement_lock,
)

client = TestClient(app)


def ap(ap_id, channel, rssi, band="2.4 GHz"):
    return {
        "ap_id": ap_id,
        "channel": channel,
        "rssi": rssi,
        "noise": -90,
        "snr": rssi + 90,
        "band": band,
        "width_mhz": 20,
    }


NETWORKS = [
    ap(1, 1, -30),
    ap(2, 1, -80),
    ap(3, 6, -60),
    ap(4, 11, -70),
    ap(5, 36, -40, "5 GHz"),
]


@pytest.fixture(autouse=True)
def reset_snapshots():
    snapshot_manager.clear()
    yield
    snapshot_manager.clear()


def create_snapshot(networks=None):
    if networks is None:
        networks = NETWORKS

    with patch(
        "jun_wifi_lab.web.app.scan_wifi",
        return_value=networks,
    ):
        response = client.post("/api/scan")

    assert response.status_code == 200

    return response.json()["snapshot_id"]


def recommend(snapshot_id, exclude_ap_id=None):
    return client.post(
        "/api/recommendation",
        json={
            "snapshot_id": snapshot_id,
            "exclude_ap_id": exclude_ap_id,
        },
    )


def test_scan_returns_snapshot():
    snapshot_id = create_snapshot()

    assert snapshot_manager.get(snapshot_id) == NETWORKS


def test_recommendation_success():
    snapshot_id = create_snapshot()

    response = recommend(snapshot_id, 1)

    assert response.status_code == 200

    data = response.json()

    assert data["snapshot_id"] == snapshot_id
    assert data["recommended_channels"] == [1]
    assert data["coverage_percent"] == 100
    assert data["excluded_ap_id"] == 1


def test_recommendation_without_exclusion():
    snapshot_id = create_snapshot()

    response = recommend(snapshot_id)

    assert response.status_code == 200
    assert response.json()["recommended_channels"] == [11]


def test_unknown_snapshot():
    response = recommend(str(uuid4()))

    assert response.status_code == 404


def test_invalid_uuid():
    response = recommend("invalid-uuid")

    assert response.status_code == 422


def test_invalid_ap_id():
    snapshot_id = create_snapshot()

    response = recommend(snapshot_id, 999)

    assert response.status_code == 422


def test_wrong_band_exclusion():
    snapshot_id = create_snapshot()

    response = recommend(snapshot_id, 5)

    assert response.status_code == 422


@pytest.mark.parametrize("ap_id", [0, -1, "1", True, 1.5])
def test_invalid_ap_id_type_or_range(ap_id):
    snapshot_id = create_snapshot()

    response = recommend(snapshot_id, ap_id)

    assert response.status_code == 422


def test_missing_snapshot_id():
    response = client.post(
        "/api/recommendation",
        json={"exclude_ap_id": 1},
    )

    assert response.status_code == 422


def test_empty_snapshot():
    snapshot_id = create_snapshot([])

    response = recommend(snapshot_id)

    assert response.status_code == 200
    assert response.json()["recommended_channels"] == []


def test_no_rescan():
    snapshot_id = create_snapshot()

    with patch(
        "jun_wifi_lab.web.app.scan_wifi"
    ) as scanner:
        response = recommend(snapshot_id, 1)

        scanner.assert_not_called()

    assert response.status_code == 200


def test_snapshot_isolation():
    first = create_snapshot([
        ap(1, 1, -30),
        ap(2, 6, -50),
        ap(3, 11, -80),
    ])

    second = create_snapshot([
        ap(1, 11, -30),
        ap(2, 6, -50),
        ap(3, 1, -80),
    ])

    assert first != second

    first_result = recommend(first).json()
    second_result = recommend(second).json()

    assert first_result["recommended_channels"] == [11]
    assert second_result["recommended_channels"] == [1]


def test_removed_snapshot():
    snapshot_id = create_snapshot()

    snapshot_manager.clear()

    response = recommend(snapshot_id)

    assert response.status_code == 404


def test_recommendation_during_measurement():
    snapshot_id = create_snapshot()

    measurement_lock.acquire()

    try:
        response = recommend(snapshot_id, 1)

        assert response.status_code == 200

    finally:
        measurement_lock.release()
