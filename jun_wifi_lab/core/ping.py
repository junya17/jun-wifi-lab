import subprocess
import re


def get_gateway() -> str:
    result = subprocess.run(
        ["route", "-n", "get", "default"],
        capture_output=True,
        text=True,
        check=True,
        timeout=5,
    )

    match = re.search(
        r"gateway:\s+(\S+)",
        result.stdout,
    )

    if not match:
        raise RuntimeError("Gateway not found")

    return match.group(1)


def measure_ping(host: str, count: int = 10) -> dict:
    result = subprocess.run(
        ["ping", "-c", str(count), host],
        capture_output=True,
        text=True,
        timeout=count + 20,
    )

    output = result.stdout

    loss = re.search(
        r"([\d.]+)% packet loss",
        output,
    )

    stats = re.search(
        r"min/avg/max/stddev\s*=\s*"
        r"([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)",
        output,
    )

    samples = [
        float(value)
        for value in re.findall(
            r"time=([\d.]+)\s*ms",
            output,
        )
    ]

    return {
        "host": host,
        "packet_loss": float(loss.group(1)) if loss else None,
        "min_ms": float(stats.group(1)) if stats else None,
        "avg_ms": float(stats.group(2)) if stats else None,
        "max_ms": float(stats.group(3)) if stats else None,
        "stddev_ms": float(stats.group(4)) if stats else None,
        "samples_ms": samples,
    }


def evaluate_latency(ms):
    if ms is None:
        return "測定不可"
    if ms < 10:
        return "非常に快適"
    if ms < 30:
        return "快適"
    if ms < 60:
        return "普通"
    if ms < 100:
        return "やや遅い"
    return "遅い"
