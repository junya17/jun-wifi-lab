from jun_wifi_lab import __version__
from threading import Lock
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from jun_wifi_lab.core.snapshot import SnapshotManager
from jun_wifi_lab.core.recommendation import recommend_channels

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from jun_wifi_lab.core.analyzer import analyze_wifi
from jun_wifi_lab.core.quality import evaluate_quality
from jun_wifi_lab.collectors.macos import collect_wifi

from jun_wifi_lab.core.ping import (
    get_gateway,
    measure_ping,
    evaluate_latency,
)

from jun_wifi_lab.core.speed import (
    measure_download,
    measure_upload,
    evaluate_speed,
)

@asynccontextmanager
async def lifespan(app):
    try:
        yield
    finally:
        stopped = await asyncio.to_thread(
            monitor_scheduler.stop
        )

        if not stopped:
            logging.getLogger(__name__).error(
                "Monitor shutdown timed out"
            )


app = FastAPI(
    lifespan=lifespan,
    title="JUN WiFi Lab",
    version=__version__,
)

measurement_lock = Lock()
snapshot_manager = SnapshotManager(
    ttl_seconds=300,
    max_snapshots=32,
)


class RecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_id: UUID
    exclude_ap_id: int | None = Field(
        default=None,
        gt=0,
        strict=True,
    )


@app.get("/")
def root():
    return {
        "application": "JUN WiFi Lab",
        "version": __version__,
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/wifi")
def wifi():
    try:
        return analyze_wifi()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Wi-Fi measurement failed",
        ) from exc


@app.get("/api/quality")
def quality():
    try:
        raw = collect_wifi()

        return {
            "raw": raw,
            "quality": evaluate_quality(raw),
        }
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Quality measurement failed",
        ) from exc


@app.post("/api/ping")
def ping():
    if not measurement_lock.acquire(blocking=False):
        raise HTTPException(409, "Measurement in progress")

    try:
        local = measure_ping(get_gateway(), count=5)
        internet = measure_ping("1.1.1.1", count=5)

        local["quality"] = evaluate_latency(local["avg_ms"])
        internet["quality"] = evaluate_latency(internet["avg_ms"])

        return {
            "local": local,
            "internet": internet,
        }

    except Exception as exc:
        raise HTTPException(503, "Ping failed") from exc

    finally:
        measurement_lock.release()


@app.post("/api/speed")
def speed():
    if not measurement_lock.acquire(blocking=False):
        raise HTTPException(409, "Measurement in progress")

    try:
        down = measure_download(25)
        up = measure_upload(10)

        down["quality"] = evaluate_speed(down["download_mbps"])
        up["quality"] = evaluate_speed(up["upload_mbps"])

        return {
            "download": down,
            "upload": up,
        }

    except Exception as exc:
        raise HTTPException(503, "Speed test failed") from exc

    finally:
        measurement_lock.release()


from pathlib import Path
from fastapi.responses import FileResponse


@app.get("/dashboard")
def dashboard():
    return FileResponse(
        Path(__file__).parent / "static" / "index.html"
    )


from datetime import datetime, timezone

from jun_wifi_lab.collectors.scanner import scan_wifi
from jun_wifi_lab.core.overlap import analyze_overlap


@app.post("/api/scan")
def scan():

    if not measurement_lock.acquire(blocking=False):
        raise HTTPException(
            409, "Measurement in progress"
        )

    try:
        networks = scan_wifi()
        report = analyze_overlap(networks)

        band_counts = {}

        for ap in networks:
            band = ap["band"]
            band_counts[band] = (
                band_counts.get(band, 0) + 1
            )

        snapshot_id = snapshot_manager.create(networks)

        return {
            "snapshot_id": snapshot_id,
            "snapshot_ttl_seconds": snapshot_manager.ttl_seconds,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "summary": {
                "detected": len(networks),
                "analyzed": len(report["networks"]),
                "overlap_pairs": len(report["overlaps"]),
                "skipped": len(report["skipped_ap_ids"]),
                "bands": band_counts,
            },
            "scan_results": networks,
            **report,
        }

    except Exception as exc:
        raise HTTPException(
            503, "Wi-Fi scan failed"
        ) from exc

    finally:
        measurement_lock.release()


@app.get("/scanner")
def scanner_dashboard():
    return FileResponse(
        Path(__file__).parent / "static" / "scanner.html"
    )


@app.post("/api/recommendation")
def recommendation(request: RecommendationRequest):

    networks = snapshot_manager.get(
        str(request.snapshot_id)
    )

    if networks is None:
        raise HTTPException(
            404,
            "Snapshot not found or expired",
        )

    try:
        result = recommend_channels(
            networks=networks,
            channels=(1, 6, 11),
            band="2.4 GHz",
            width_mhz=20,
            exclude_ap_id=request.exclude_ap_id,
        )

    except ValueError as exc:
        raise HTTPException(
            422,
            "Invalid recommendation parameters",
        ) from exc

    return {
        "snapshot_id": str(request.snapshot_id),
        **result,
    }


@app.get("/intelligence")
def intelligence_dashboard():
    return FileResponse(
        Path(__file__).parent
        / "static"
        / "intelligence.html"
    )


# Temporal Intelligence

from fastapi import Query
from jun_wifi_lab.storage.history import HistoryStore
from jun_wifi_lab.core.measurement import record_measurement


def get_history_store():
    return HistoryStore(
        "data/live_history.sqlite3"
    )


@app.post("/api/history/record")
def history_record():
    if not measurement_lock.acquire(blocking=False):
        raise HTTPException(
            409, "Measurement in progress"
        )

    try:
        return record_measurement(
            get_history_store()
        )

    except Exception as exc:
        raise HTTPException(
            503, "History measurement failed"
        ) from exc

    finally:
        measurement_lock.release()


@app.get("/api/history")
def history_list(
    limit: int = Query(default=100, ge=1, le=10000),
    minutes: int | None = Query(
        default=None, ge=1, le=1440
    ),
):
    try:
        store = get_history_store()

        if minutes is None:
            records = store.recent(limit=limit)
        else:
            records = store.recent_minutes(
                minutes=minutes,
                limit=limit,
            )

        return {
            "count": len(records),
            "measurements": records,
        }

    except Exception as exc:
        raise HTTPException(
            503, "History retrieval failed"
        ) from exc


# Background monitoring

from jun_wifi_lab.core.scheduler import MeasurementScheduler


from jun_wifi_lab.core.monitor_stats import MonitorStats


monitor_stats = MonitorStats()


def scheduled_measurement():
    if not measurement_lock.acquire(blocking=False):
        monitor_stats.record_skipped()
        return

    try:
        record_measurement(get_history_store())
        monitor_stats.record_success()
    except Exception:
        monitor_stats.record_failure()
        raise
    finally:
        measurement_lock.release()


monitor_scheduler = MeasurementScheduler(
    scheduled_measurement,
    interval=30,
)


@app.post("/api/monitor/start")
def monitor_start():
    if not monitor_scheduler.start():
        raise HTTPException(
            409, "Monitor already running"
        )

    return {
        "running": True,
        "interval": monitor_scheduler.interval,
    }


@app.post("/api/monitor/stop")
def monitor_stop():
    if not monitor_scheduler.stop():
        raise HTTPException(
            503, "Monitor stop timed out"
        )

    return {"running": False}


@app.get("/api/monitor/status")
def monitor_status():
    return {
        "running": monitor_scheduler.running,
        "interval": monitor_scheduler.interval,
    }


@app.get("/api/monitor/stats")
def monitor_statistics():
    return monitor_stats.snapshot()


@app.get("/temporal")
def temporal_dashboard():
    from pathlib import Path

    return FileResponse(
        Path(__file__).parent / "static" / "temporal.html"
    )


# Anomaly Detection API
from jun_wifi_lab.core.anomaly import detect_anomalies


@app.get("/api/anomalies")
def anomaly_list(
    minutes: int | None = Query(default=60, ge=1, le=1440),
    limit: int = Query(default=10000, ge=1, le=10000),
    all_history: bool = Query(default=False),
):
    try:
        store = get_history_store()

        if all_history:
            minutes = None

        if minutes is None:
            rows = store.recent(limit=limit)
        else:
            rows = store.recent_minutes(
                minutes=minutes,
                limit=limit,
            )

        events = detect_anomalies(rows)

        summary = {
            "SIGNAL_DROP": 0,
            "SIGNAL_RECOVERY": 0,
            "LOW_SIGNAL": 0,
            "LOW_SNR": 0,
            "NOISE_SPIKE": 0,
            "DATA_GAP": 0,
        }

        for event in events:
            summary[event["type"]] += 1

        return {
            "minutes": minutes,
            "samples": len(rows),
            "count": len(events),
            "summary": summary,
            "events": events,
        }

    except Exception as exc:
        raise HTTPException(
            503, "Anomaly analysis failed"
        ) from exc


# Unified Temporal Intelligence API
@app.get("/api/temporal")
def temporal_analysis(
    minutes: int = Query(default=15, ge=1, le=1440),
    limit: int = Query(default=10000, ge=1, le=10000),
    all_history: bool = Query(default=False),
):
    try:
        store = get_history_store()

        if all_history:
            rows = store.recent(limit=limit)
        else:
            rows = store.recent_minutes(
                minutes=minutes,
                limit=limit,
            )

        events = detect_anomalies(rows)

        warnings = sum(
            event["severity"] == "warning"
            for event in events
        )

        return {
            "minutes": None if all_history else minutes,
            "count": len(rows),
            "measurements": rows,
            "anomalies": {
                "count": len(events),
                "warnings": warnings,
                "info": len(events) - warnings,
                "events": events,
            },
        }

    except Exception as exc:
        raise HTTPException(
            503, "Temporal analysis failed"
        ) from exc


# Event Inspection API
from datetime import datetime, timedelta, timezone


@app.get("/api/temporal/inspect")
def temporal_inspect(
    center: datetime,
    minutes: int = Query(default=5, ge=1, le=60),
):
    if center.utcoffset() is None:
        raise HTTPException(
            422, "Timezone required"
        )

    center = center.astimezone(timezone.utc)

    try:
        start = center - timedelta(minutes=minutes)
        end = center + timedelta(minutes=minutes)
    except OverflowError as exc:
        raise HTTPException(
            422, "Invalid inspection window"
        ) from exc

    try:
        store = get_history_store()

        rows = store.between(start, end)

        events = detect_anomalies(rows)

        warnings = sum(
            event["severity"] == "warning"
            for event in events
        )

        return {
            "mode": "inspection",
            "center": center.isoformat(),
            "start": start.isoformat(),
            "end": end.isoformat(),
            "window_minutes": minutes * 2,
            "count": len(rows),
            "measurements": rows,
            "anomalies": {
                "count": len(events),
                "warnings": warnings,
                "info": len(events) - warnings,
                "events": events,
            },
        }

    except Exception as exc:
        raise HTTPException(
            503, "Inspection analysis failed"
        ) from exc


# Event Inspection API
from datetime import datetime, timedelta, timezone


@app.get("/api/temporal/inspect")
def temporal_inspect(
    center: datetime,
    minutes: int = Query(default=5, ge=1, le=60),
):
    if center.utcoffset() is None:
        raise HTTPException(
            422, "Timezone required"
        )

    center = center.astimezone(timezone.utc)

    try:
        start = center - timedelta(minutes=minutes)
        end = center + timedelta(minutes=minutes)
    except OverflowError as exc:
        raise HTTPException(
            422, "Invalid inspection window"
        ) from exc

    try:
        store = get_history_store()

        rows = store.between(start, end)

        events = detect_anomalies(rows)

        warnings = sum(
            event["severity"] == "warning"
            for event in events
        )

        return {
            "mode": "inspection",
            "center": center.isoformat(),
            "start": start.isoformat(),
            "end": end.isoformat(),
            "window_minutes": minutes * 2,
            "count": len(rows),
            "measurements": rows,
            "anomalies": {
                "count": len(events),
                "warnings": warnings,
                "info": len(events) - warnings,
                "events": events,
            },
        }

    except Exception as exc:
        raise HTTPException(
            503, "Inspection analysis failed"
        ) from exc
