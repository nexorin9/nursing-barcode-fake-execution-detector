# Nursing Barcode Execution Loop Fake Execution Detection Engine

## Project Overview

This project addresses the "fake execution" problem in hospital nursing barcode execution loops, providing temporal anomaly detection capabilities. By analyzing HIS order execution timestamp sequences, it automatically detects fake execution patterns such as "batch scanning" and "abnormally short scan-to-execution intervals", outputting department fake execution risk rankings and correction lists for head nurses and nursing departments to conduct quality management.

## Core Features

- **Temporal Anomaly Detection**: Uses Isolation Forest + EWMA Control Chart composite detection algorithm
- **Multiple Fake Execution Pattern Recognition**:
  - Batch scanning (same nurse executes large number of orders in short time)
  - Abnormally short scan-to-execution interval (physically impossible speed)
  - Comprehensive suspicious pattern analysis
- **Multi-dimensional Reports**: CLI color output + HTML visualization report
- **Department Correction List**: Auto-generated correction suggestions with JSON/CSV export

## Technical Architecture

- **Python Core Engine** (Data Adapter Layer, Temporal Anomaly Detection Engine, Report Generation Layer)
- **TypeScript/Node.js CLI** (Command Line Interface, calling Python Core)

### Core Modules

| Module | Description |
|--------|-------------|
| `src/data/` | Data adapter layer (CSV/JSON reading, simulated data generation) |
| `src/engine/` | Anomaly detection engine (Isolation Forest, EWMA, composite detection) |
| `src/report/` | Report generation layer (CLI color, HTML visualization, correction list) |

## Installation

### Python Dependencies

```bash
pip install -r requirements.txt
```

### TypeScript CLI

```bash
cd cli
npm install
npm run build
```

## Usage

### Generate Sample Data

```bash
python src/main.py --generate-sample-data
```

### Run Detection

```bash
python src/main.py --data-path data/sample_mixed.csv --format both
```

### CLI Commands

```bash
# Detect fake execution
npm run start -- detect --data-path ../data/sample_mixed.csv

# Generate sample data
npm run start -- sample

# View HTML report
npm run start -- serve --port 8080 --open
```

## Output Description

- **CLI Report**: Color output of department risk rankings, nurse anomaly summaries
- **HTML Report**: Contains heatmaps, scatter plots, timelines and other visualizations
- **Correction List**: JSON/CSV format, contains correction suggestions

## Ethical Statement

**Important**: This system is for nursing quality management and continuous improvement purposes only, not for performance punishment or layoff decisions. Detection results should be used in conjunction with manual review to avoid mechanical application.

## Data Format

CSV format fields:
- `patient_id`: Patient ID
- `nurse_id`: Nurse ID
- `order_id`: Order ID
- `scan_time`: Scan time
- `exec_time`: Execution time
- `dept_name`: Department name

## License

MIT

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
