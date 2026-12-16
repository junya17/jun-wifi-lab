# JUN WiFi Lab

![Version](https://img.shields.io/badge/version-0.3.0-blue)
![Platform](https://img.shields.io/badge/platform-macOS-lightgrey)
![Python](https://img.shields.io/badge/Python-3.11+-blue)
![Tests](https://github.com/junya17/jun-wifi-lab/actions/workflows/tests.yml/badge.svg)

A wireless network analysis, diagnostics, and
research toolkit for macOS, built with Python,
CoreWLAN, and FastAPI.

## Features

### Live Network Monitor

- Real-time Wi-Fi signal monitoring
- RSSI, noise, and SNR analysis
- Channel and frequency analysis
- Wi-Fi 6 MCS and theoretical PHY rate calculation
- Network quality classification

### Wi-Fi Scanner

- Nearby access point discovery
- Native macOS CoreWLAN integration
- Administrator-free wireless scanning
- RSSI, noise, and SNR measurements
- Channel and bandwidth identification
- Frequency band classification

### Channel Analyzer

- Nominal frequency range calculation
- 2.4 GHz and 5 GHz visualization
- Channel overlap detection
- Partial and full bandwidth overlap analysis
- Overlap percentage calculation

### Network Performance

- Local and internet latency measurement
- Packet loss measurement
- Download and upload speed testing

### Web Interface

- Real-time monitoring dashboard
- Interactive wireless scanner
- Channel distribution visualization
- REST API
- Measurement concurrency control

## Architecture

    macOS Wireless Hardware
              |
      +-------+-------+
      |               |
    wdutil        CoreWLAN
      |               |
    Collector      Scanner
      |               |
      +-------+-------+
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
- Administrator authorization for wdutil

## Installation

    git clone https://github.com/junya17/jun-wifi-lab.git
    cd jun-wifi-lab
    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

## Usage

    sudo -v
    python -m uvicorn jun_wifi_lab.web.app:app \
        --host 127.0.0.1 --port 8000

### Web Interfaces

- Dashboard: http://127.0.0.1:8000/dashboard
- Scanner: http://127.0.0.1:8000/scanner
- API documentation: http://127.0.0.1:8000/docs

## REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Health check |
| GET | /api/wifi | Wi-Fi analysis |
| GET | /api/quality | Network quality |
| POST | /api/ping | Latency measurement |
| POST | /api/speed | Speed measurement |
| POST | /api/scan | Wireless scanning and overlap analysis |

## Testing

    python -m pip install -r requirements-dev.txt
    python -m pytest -v

The test suite covers signal calculations,
MCS calculations, quality classification,
channel overlap analysis, and mocked scanner APIs.

GitHub Actions runs automated tests on macOS.

## Roadmap

- Extended channel bandwidth support
- Advanced channel analysis
- OFDM and QAM simulation
- Signal and noise simulation
- Indoor wireless heatmaps
- Historical measurement analysis
- Network security analysis
- AI-powered network diagnostics

## Limitations

- Currently designed for macOS.
- Live Wi-Fi collection via wdutil requires sudo authorization.
- Scan results may vary between measurements.
- Channel overlap analysis currently supports selected
  2.4 GHz and 5 GHz bandwidths.
- Unsupported channel configurations are excluded
  from overlap calculations.
- Channel visualization represents nominal bandwidth,
  not a measured RF spectrum.
- Channel overlap does not establish actual interference.
- Quality thresholds are heuristic.
- PHY calculations assume full-band Wi-Fi 6 transmission.
- Speed tests depend on external measurement servers.

## Privacy

The dashboard runs locally on the loopback interface.

The scanner does not collect or store SSIDs or BSSIDs
in its application-level results.

Access point IDs are temporary and specific to each scan.

Speed tests communicate with Cloudflare measurement
servers using generated test data.

## Author

Junya Taniguchi
