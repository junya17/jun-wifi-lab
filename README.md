# JUN WiFi Lab

![Version](https://img.shields.io/badge/version-0.5.0-blue)
![Platform](https://img.shields.io/badge/platform-macOS-lightgrey)
![Python](https://img.shields.io/badge/Python-3.11+-blue)
![Tests](https://github.com/junya17/jun-wifi-lab/actions/workflows/tests.yml/badge.svg)

A wireless network analysis, diagnostics, and
research toolkit for macOS, built with Python,
CoreWLAN, and FastAPI.

**Find out how your Wi-Fi connection changes over time, inspect nearby channels, and investigate signal drops from a local browser dashboard.**

| I want to... | Start here |
| --- | --- |
| Track RSSI, noise and SNR over time | [Temporal Intelligence](#temporal-intelligence--v050) |
| Understand nearby channel overlap | [Wi-Fi scanner and channel analysis](#wi-fi-scanner) |
| Measure latency and throughput | [Network performance](#network-performance) |
| Understand the underlying model | [Mathematical model](#mathematical-model) |

## Quick start: monitor your Wi-Fi

On macOS with Python 3.11+, run:

```bash
git clone https://github.com/junya17/jun-wifi-lab.git
cd jun-wifi-lab
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn jun_wifi_lab.web.app:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/temporal> and click **START**. The temporal monitor does not require sudo; some other diagnostics do. You can inspect the RSSI, noise and SNR history and review rule-based anomaly events. These events identify changes, not their root causes.

## Temporal Intelligence — v0.5.0

A time-series Wi-Fi monitoring and analysis platform for macOS.

### Features

- Unprivileged telemetry using Apple CoreWLAN
- Persistent SQLite measurement history
- Background monitoring at 30-second intervals
- Thread-safe monitoring statistics
- Real-time RSSI, noise and SNR charts
- Historical time-range analysis
- Crosshair and sample inspection
- Rule-based anomaly detection
- Anomaly timeline and chart overlays
- Event Jump and Back to Live
- Interactive time zoom and pan
- RSSI Focus and adaptive scaling

### Anomaly Detection

| Event | Description |
|---|---|
| SIGNAL_DROP | Sudden signal decrease |
| SIGNAL_RECOVERY | Sudden signal recovery |
| LOW_SIGNAL | Weak received signal |
| LOW_SNR | Low signal-to-noise ratio |
| NOISE_SPIKE | Sudden noise increase |
| DATA_GAP | Missing measurement interval |

### Temporal Dashboard

Start the local server:

    python -m uvicorn jun_wifi_lab.web.app:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000/temporal

Click START to begin monitoring.

### Interactive Controls

| Control | Action |
|---|---|
| Mouse wheel | Time zoom |
| Drag | Pan |
| Double click | Reset view |
| Event click | Inspect a 10-minute window |
| RSSI Focus | Isolate signal strength |
| Auto Scale | Adaptive vertical axis |
| Back to Live | Resume live visualization |

### Privacy and Limitations

- Measurement history is stored locally.
- Temporal monitoring does not require sudo.
- Existing diagnostics may require elevated privileges.
- Anomaly detection is rule-based.
- Detected anomalies do not establish root causes.
- Zoom and pan use the loaded dataset.
- Monitoring requires a running local server.
- Designed for single-worker local operation.
- Monitoring statistics reset on server restart.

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

### Intelligent Channel Analyzer

- RSSI-based overlapping-channel power estimation
- Linear power aggregation in milliwatts
- Co-primary, full, and partial overlap classification
- Experimental 2.4 GHz HT40 channel decoding
- Channel interference ranking
- Channel recommendations for 2.4 GHz channels 1, 6, and 11
- Manual exclusion of a verified access point
- Analysis coverage reporting
- Recommendation suppression when analysis is incomplete
- Thread-safe, temporary scan snapshot management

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

## Mathematical Model

The channel intelligence engine estimates nominal
overlapping-channel power using received signal strength
and frequency overlap.

Received power:

    P_mW = 10 ** (RSSI_dBm / 10)

Estimated overlapping power:

    P_overlap = P_mW * (overlap_MHz / bandwidth_MHz)

Aggregate overlapping power:

    P_total = sum(P_overlap)

Conversion back to dBm:

    P_dBm = 10 * log10(P_total)

The model assumes uniform power distribution across
nominal channel bandwidth.

These calculations estimate potential overlapping power,
not measured interference or actual channel utilization.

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
- Channel Intelligence: http://127.0.0.1:8000/intelligence
- API documentation: http://127.0.0.1:8000/docs

## REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Health check |
| GET | /api/wifi | Wi-Fi analysis |
| GET | /api/quality | Network quality |
| POST | /api/ping | Latency measurement |
| POST | /api/speed | Speed measurement |
| POST | /api/scan | Wireless scanning, overlap analysis, and snapshot creation |
| POST | /api/recommendation | Snapshot-based channel recommendations |

### Channel Recommendation

First, create a scan snapshot:

    curl -X POST http://127.0.0.1:8000/api/scan

Use the returned snapshot_id to request a recommendation:

    curl -X POST http://127.0.0.1:8000/api/recommendation \
        -H 'Content-Type: application/json' \
        -d '{"snapshot_id":"YOUR_SNAPSHOT_ID","exclude_ap_id":null}'

The recommendation engine evaluates channels 1, 6,
and 11 in the 2.4 GHz band at 20 MHz.

An access point can be excluded using its verified
AP ID from the same scan snapshot.

Expired or unknown snapshots return HTTP 404.
Invalid recommendation parameters return HTTP 422.

Recommendations are based on estimated overlapping
power, not directly measured interference.

## Testing

    python -m pip install -r requirements-dev.txt
    python -m pytest -v

The test suite covers signal calculations,
MCS calculations, quality classification,
channel overlap analysis, interference estimation,
HT40 decoding, overlap classification, channel diagnostics,
recommendation logic, snapshot management, and mocked APIs.

GitHub Actions runs automated tests on macOS.

## Roadmap

- Extended channel bandwidth support
- Airtime-aware channel analysis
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
- HT40 secondary-channel decoding relies on experimental
  parsing of CoreWLAN channel descriptions.
- The recommendation engine currently evaluates
  2.4 GHz channels 1, 6, and 11 at 20 MHz.
- Actual airtime and interference are not measured.
- Channel recommendations do not guarantee improved throughput.
- Access point identity must be verified manually.
- Scan snapshots expire after 300 seconds.
- Snapshot storage is limited to 32 entries.
- Snapshots are stored in process-local memory and are
  not shared between server processes.
- Quality thresholds are heuristic.
- PHY calculations assume full-band Wi-Fi 6 transmission.
- Speed tests depend on external measurement servers.

## Privacy

The dashboard runs locally on the loopback interface.

The scanner does not collect or store SSIDs or BSSIDs
in its application-level results.

Access point IDs are temporary and specific to each scan.

Scan snapshots are stored temporarily in memory
and are not persisted to disk.

Speed tests communicate with Cloudflare measurement
servers using generated test data.

## Author

Junya Taniguchi

## Feedback and related projects

Bug reports, reproducible experiments and technical feedback are welcome via [GitHub Issues](https://github.com/junya17/jun-wifi-lab/issues). Please avoid including private images, credentials, network identifiers or other sensitive data in public reports.

Explore more technical projects on [Junya Taniguchi's GitHub profile](https://github.com/junya17).
