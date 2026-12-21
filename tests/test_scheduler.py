from threading import Event

import pytest

from jun_wifi_lab.core.scheduler import MeasurementScheduler


def test_start_and_stop():
    called = Event()

    scheduler = MeasurementScheduler(
        called.set, interval=1
    )

    try:
        assert scheduler.start() is True
        assert called.wait(timeout=3)
        assert scheduler.running is True
    finally:
        assert scheduler.stop() is True

    assert scheduler.running is False


def test_duplicate_start():
    scheduler = MeasurementScheduler(
        lambda: None, interval=1
    )

    try:
        assert scheduler.start() is True
        assert scheduler.start() is False
    finally:
        scheduler.stop()


def test_stop_before_start():
    scheduler = MeasurementScheduler(
        lambda: None
    )

    assert scheduler.stop() is True
    assert scheduler.running is False


def test_restart():
    called = Event()

    scheduler = MeasurementScheduler(
        called.set, interval=1
    )

    for _ in range(2):
        called.clear()

        try:
            assert scheduler.start() is True
            assert called.wait(timeout=3)
        finally:
            assert scheduler.stop() is True


def test_recovery_after_failure():
    recovered = Event()
    calls = []

    def task():
        calls.append(1)

        if len(calls) == 1:
            raise RuntimeError("Simulated failure")

        recovered.set()

    scheduler = MeasurementScheduler(
        task, interval=1
    )

    try:
        scheduler.start()
        assert recovered.wait(timeout=5)
        assert len(calls) >= 2
    finally:
        scheduler.stop()


@pytest.mark.parametrize(
    "interval",
    [0, -1, 86401, True, "30",
     float("nan"), float("inf")]
)
def test_invalid_interval(interval):
    with pytest.raises(ValueError):
        MeasurementScheduler(
            lambda: None,
            interval=interval
        )


def test_stop_timeout():
    entered = Event()
    release = Event()

    def task():
        entered.set()
        release.wait(timeout=5)

    scheduler = MeasurementScheduler(
        task, interval=1
    )

    try:
        assert scheduler.start() is True
        assert entered.wait(timeout=3)

        assert scheduler.stop(timeout=0.01) is False
        assert scheduler.running is True

        assert scheduler.start() is False

    finally:
        release.set()
        assert scheduler.stop(timeout=3) is True

    assert scheduler.running is False
