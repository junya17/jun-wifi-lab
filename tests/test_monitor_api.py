import pytest
from threading import Event
from fastapi.testclient import TestClient

from jun_wifi_lab.web import app as web
from jun_wifi_lab.core.scheduler import MeasurementScheduler


@pytest.fixture
def monitor_client(monkeypatch):
    called = Event()

    scheduler = MeasurementScheduler(
        called.set, interval=30
    )

    monkeypatch.setattr(
        web, "monitor_scheduler", scheduler
    )

    try:
        with TestClient(web.app) as client:
            yield client, scheduler, called
    finally:
        scheduler.stop()


def test_initial_status(monitor_client):
    client, scheduler, called = monitor_client

    response = client.get("/api/monitor/status")

    assert response.status_code == 200
    assert response.json()["running"] is False


def test_monitor_start(monitor_client):
    client, scheduler, called = monitor_client

    response = client.post("/api/monitor/start")

    assert response.status_code == 200
    assert response.json()["running"] is True
    assert called.wait(timeout=3)


def test_duplicate_start(monitor_client):
    client, scheduler, called = monitor_client

    assert client.post(
        "/api/monitor/start"
    ).status_code == 200

    assert client.post(
        "/api/monitor/start"
    ).status_code == 409


def test_monitor_stop(monitor_client):
    client, scheduler, called = monitor_client

    client.post("/api/monitor/start")

    response = client.post("/api/monitor/stop")

    assert response.status_code == 200
    assert response.json()["running"] is False
    assert scheduler.running is False


def test_stop_before_start(monitor_client):
    client, scheduler, called = monitor_client

    response = client.post("/api/monitor/stop")

    assert response.status_code == 200
    assert response.json()["running"] is False


def test_measurement_lock(monkeypatch):
    called = Event()

    monkeypatch.setattr(
        web, "record_measurement",
        lambda store: called.set()
    )

    web.measurement_lock.acquire()

    try:
        web.scheduled_measurement()
        assert not called.is_set()
    finally:
        web.measurement_lock.release()


def test_scheduled_measurement(monkeypatch):
    called = Event()

    monkeypatch.setattr(
        web, "get_history_store", lambda: None
    )

    monkeypatch.setattr(
        web, "record_measurement",
        lambda store: called.set()
    )

    web.scheduled_measurement()

    assert called.is_set()
    assert not web.measurement_lock.locked()


def test_stop_timeout(monitor_client, monkeypatch):
    client, scheduler, called = monitor_client

    monkeypatch.setattr(
        scheduler, "stop", lambda: False
    )

    response = client.post("/api/monitor/stop")

    assert response.status_code == 503


def test_shutdown_stops_monitor(monkeypatch):
    called = Event()

    scheduler = MeasurementScheduler(
        called.set, interval=30
    )

    monkeypatch.setattr(
        web, "monitor_scheduler", scheduler
    )

    try:
        with TestClient(web.app) as client:
            response = client.post(
                "/api/monitor/start"
            )

            assert response.status_code == 200
            assert called.wait(timeout=3)
            assert scheduler.running is True

        assert scheduler.running is False

    finally:
        scheduler.stop()


@pytest.fixture
def isolated_stats(monkeypatch):
    from jun_wifi_lab.core.monitor_stats import MonitorStats

    stats = MonitorStats()
    monkeypatch.setattr(web, "monitor_stats", stats)
    return stats


def test_stats_api(isolated_stats):
    with TestClient(web.app) as client:
        response = client.get("/api/monitor/stats")

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_stats_success(monkeypatch, isolated_stats):
    monkeypatch.setattr(
        web, "get_history_store", lambda: None
    )

    monkeypatch.setattr(
        web, "record_measurement", lambda store: {}
    )

    web.scheduled_measurement()

    result = isolated_stats.snapshot()

    assert result["success"] == 1
    assert result["total"] == 1


def test_stats_failure(monkeypatch, isolated_stats):
    def fail(store):
        raise RuntimeError("Measurement failed")

    monkeypatch.setattr(
        web, "get_history_store", lambda: None
    )

    monkeypatch.setattr(
        web, "record_measurement", fail
    )

    with pytest.raises(RuntimeError):
        web.scheduled_measurement()

    assert isolated_stats.snapshot()["failure"] == 1
    assert not web.measurement_lock.locked()


def test_stats_skipped(isolated_stats):
    web.measurement_lock.acquire()

    try:
        web.scheduled_measurement()
    finally:
        web.measurement_lock.release()

    assert isolated_stats.snapshot()["skipped"] == 1
