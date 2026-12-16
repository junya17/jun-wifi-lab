# JUN WiFi Lab

A wireless network analysis and diagnostics toolkit
for macOS, built with Python and FastAPI.

## Features

- Real-time Wi-Fi signal monitoring
- RSSI, noise and SNR analysis
- Channel and frequency analysis
- Wi-Fi 6 MCS and theoretical PHY rate calculation
- Network quality classification
- Local and internet latency measurement
- Packet loss measurement
- Download and upload speed testing
- Real-time web dashboard

## Architecture

    macOS Wi-Fi Collector
            |
    Analysis Engines
            |
        FastAPI
            |
    Web Dashboard

## Requirements

- macOS
- Python 3.11+
- curl 7.70+
- Administrator access for wdutil

## Installation

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## Usage

    sudo -v
    python -m uvicorn jun_wifi_lab.web.app:app \
        --host 127.0.0.1 --port 8000

Open:

    http://127.0.0.1:8000/dashboard

## Testing

    pip install -r requirements-dev.txt
    python -m pytest -v

## Roadmap

- Wi-Fi access point scanning
- Channel visualization
- OFDM and QAM simulation
- Indoor wireless heatmaps
- Network security analysis
- AI-powered network diagnostics

## Limitations

- Currently designed for macOS.
- Wi-Fi collection requires sudo authorization.
- Speed tests depend on external measurement servers.
- Quality thresholds are heuristic.
- PHY calculations assume full-band Wi-Fi 6 transmission.

## Privacy

The dashboard runs locally.
Speed tests communicate with Cloudflare measurement
servers using generated test data.

## Author

Junya Taniguchi
