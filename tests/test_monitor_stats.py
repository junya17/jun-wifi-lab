from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from jun_wifi_lab.core.monitor_stats import MonitorStats


def test_initial_stats():
    stats = MonitorStats().snapshot()

    assert stats["total"] == 0
    assert stats["success"] == 0
    assert stats["failure"] == 0
    assert stats["skipped"] == 0
    assert stats["success_rate"] is None
    assert stats["last_success"] is None
    assert stats["last_failure"] is None


def test_success():
    stats = MonitorStats()
    stats.record_success()

    result = stats.snapshot()

    assert result["success"] == 1
    assert result["success_rate"] == 100.0
    assert result["last_success"] is not None


def test_failure():
    stats = MonitorStats()
    stats.record_failure()

    result = stats.snapshot()

    assert result["failure"] == 1
    assert result["success_rate"] == 0.0
    assert result["last_failure"] is not None


def test_skipped():
    stats = MonitorStats()
    stats.record_skipped()

    result = stats.snapshot()

    assert result["skipped"] == 1
    assert result["total"] == 1
    assert result["success_rate"] == 0.0


def test_success_rate():
    stats = MonitorStats()

    for _ in range(117):
        stats.record_success()

    for _ in range(2):
        stats.record_failure()

    stats.record_skipped()

    result = stats.snapshot()

    assert result["total"] == 120
    assert result["success_rate"] == 97.5


def test_utc_timestamp():
    stats = MonitorStats()
    stats.record_success()

    timestamp = datetime.fromisoformat(
        stats.snapshot()["last_success"]
    )

    assert timestamp.utcoffset().total_seconds() == 0


def test_concurrent_updates():
    stats = MonitorStats()

    def worker():
        for _ in range(100):
            stats.record_success()
            stats.record_failure()
            stats.record_skipped()

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(lambda _: worker(), range(10)))

    result = stats.snapshot()

    assert result["success"] == 1000
    assert result["failure"] == 1000
    assert result["skipped"] == 1000
    assert result["total"] == 3000
    assert result["success_rate"] == 33.33
