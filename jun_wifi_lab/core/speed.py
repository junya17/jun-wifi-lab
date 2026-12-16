import subprocess
import json


def measure_download(size_mb: int = 25) -> dict:

    if not 1 <= size_mb <= 100:
        raise ValueError("Size must be 1-100 MB")

    size_bytes = size_mb * 1_000_000

    url = (
        "https://speed.cloudflare.com/"
        f"__down?bytes={size_bytes}"
    )

    result = subprocess.run(
        [
            "curl",
            "--silent",
            "--show-error",
            "--fail",
            "--location",
            "--max-time", "30",
            "--output", "/dev/null",
            "--write-out", "%{json}",
            url,
        ],
        capture_output=True,
        text=True,
        timeout=35,
        check=True,
    )

    data = json.loads(result.stdout)

    received = int(data["size_download"])
    elapsed = float(data["time_total"])

    if received != size_bytes:
        raise RuntimeError("Incomplete download")

    speed = received * 8 / elapsed / 1_000_000

    return {
        "http_status": data["http_code"],
        "bytes": received,
        "elapsed_seconds": round(elapsed, 3),
        "download_mbps": round(speed, 2),
    }


def evaluate_speed(mbps):
    if mbps is None:
        return "測定不可"
    if mbps >= 300:
        return "非常に高速"
    if mbps >= 100:
        return "高速"
    if mbps >= 30:
        return "快適"
    if mbps >= 10:
        return "普通"
    return "低速"


def measure_upload(size_mb: int = 10) -> dict:
    if not 1 <= size_mb <= 25:
        raise ValueError("Size must be 1-25 MB")

    size_bytes = size_mb * 1_000_000
    payload = bytes(size_bytes)

    result = subprocess.run(
        [
            "curl",
            "--silent",
            "--show-error",
            "--fail",
            "--max-time", "30",
            "--header", "Content-Type: application/octet-stream",
            "--data-binary", "@-",
            "--output", "/dev/null",
            "--write-out", "%{json}",
            "https://speed.cloudflare.com/__up",
        ],
        input=payload,
        capture_output=True,
        timeout=35,
        check=True,
    )

    data = json.loads(result.stdout)

    uploaded = int(data["size_upload"])
    elapsed = float(data["time_total"])

    if uploaded != size_bytes:
        raise RuntimeError("Incomplete upload")

    speed = uploaded * 8 / elapsed / 1_000_000

    return {
        "http_status": data["http_code"],
        "bytes": uploaded,
        "elapsed_seconds": round(elapsed, 3),
        "upload_mbps": round(speed, 2),
    }
