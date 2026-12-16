from threading import Lock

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

app = FastAPI(
    title="JUN WiFi Lab",
    version="0.2.0",
)

measurement_lock = Lock()


@app.get("/")
def root():
    return {
        "application": "JUN WiFi Lab",
        "version": "0.2.0",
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
