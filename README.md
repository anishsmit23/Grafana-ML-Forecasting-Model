<div align="center">

<img src="https://raw.githubusercontent.com/grafana/grafana/main/public/img/grafana_icon.svg" alt="Grafana logo" width="90">

<img src="docs/images/banner.svg" alt="Animated metric line with an anomaly and a forecast range" width="100%">

# Predictive Observability & Incident Intelligence

### Spot trouble in your apps early, and see why it may be happening

**Machine learning for log anomaly detection, metric forecasting and incident grouping on Grafana OSS**

[![CI](https://github.com/anishsmit23/Grafana-ML-Forecasting-Model/actions/workflows/ci.yml/badge.svg)](https://github.com/anishsmit23/Grafana-ML-Forecasting-Model/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/License-MIT%20OR%20Apache--2.0-blue)
![Status](https://img.shields.io/badge/Status-MVP-yellow)
![Runs](https://img.shields.io/badge/Runs-Locally-success)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Storage-4169E1?logo=postgresql&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)


![Grafana](https://img.shields.io/badge/Grafana-OSS-F46800?logo=grafana&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-Metrics-E6522C?logo=prometheus&logoColor=white)
![Loki](https://img.shields.io/badge/Loki-Logs-F5A800?logo=grafana&logoColor=white)

[What it does](#what-it-does) • [Architecture](#architecture) • [Quick start](#quick-start) • [Demo](#try-a-failure) • [API](#rest-api) • [Scorecard](#evaluation-scorecard)

</div>

---

## What it does

Think of it as a **smart control room for your applications**.

Your apps constantly produce **logs** (messages about what happened) and **metrics** (numbers such as CPU use or error rate). This project:

1. **Learns** what normal looks like.
2. **Notices** when something unusual happens.
3. **Predicts** where the numbers are heading in the near term.
4. **Groups** related warnings into one **incident**.
5. **Shows** the evidence, likely causes and suggested next steps.

**Everything runs on your own machine.** No paid cloud monitoring or ML service is needed.

### Why is it useful?

| Usual monitoring | This project |
|:---|:---|
| Fixed limits, such as "alert above 80%" | Learns patterns and spots changes |
| Many separate alerts | Groups related alerts into one incident |
| You react after things break | Warns you about expected problems |
| You collect evidence by hand | Saves the evidence with each incident |

## Key features

| Feature | In simple words |
|:---|:---|
| **Log intelligence** | Finds repeating message patterns (Drain3) and odd behaviour (statistics and Isolation Forest) |
| **Forecasting** | Predicts metrics with a likely range (Seasonal Naive, ETS, ARIMA) |
| **Anomaly detection** | Flags values that fall far from what was expected |
| **Early warnings** | Warns separately when things are expected to get worse |
| **Incident grouping** | Links alerts by time, service dependency and signal type |
| **Incident tracking** | Keeps evidence, ranked causes, advice and history |
| **Dashboards** | Five ready-made Grafana operational dashboards plus a fixed synthetic Incident Demo |
| **Real checkout demo** | Gateway and payment services backed by PostgreSQL, with steady traffic and request tracking |
| **Failure simulation** | Ten controlled failure scenarios you can start and stop |
| **Repeatable research** | Offline tests, synthetic experiments and TraceBench evaluation |

## Architecture

```mermaid
flowchart TB
    subgraph S["1. Applications"]
        A["Five demo services"]
    end

    subgraph T["2. Collect"]
        B["Grafana Alloy"]
        C[("Loki<br/>logs")]
        D[("Prometheus<br/>metrics")]
    end

    subgraph M["3. Analyse"]
        E["Python ML worker"]
        G[("Saved models")]
        F[("PostgreSQL<br/>anomalies, forecasts, incidents")]
    end

    subgraph V["4. View"]
        I["Grafana dashboards"]
        H["FastAPI"]
        J["Your tools"]
    end

    A -->|JSON logs| B --> C
    A -->|metrics| D
    C --> E
    D --> E
    E --> G
    E --> F
    F --> H --> J
    C --> I
    D --> I
    F --> I

    classDef source fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#4e342e
    classDef brain fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef view fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20
    class A,B source
    class C,D,F,G store
    class E brain
    class H,I,J view
```

- The ML worker runs separately from data collection and the API. If one detector or backend fails, unrelated work carries on.
- The **gateway** and **payment** services handle real checkout requests. Each records its writes in its own PostgreSQL table, and request and trace IDs are passed from one to the other.
- The other three services only simulate monitoring data.

## How the ML works

```mermaid
flowchart LR
    A["Learn"] --> B["Forecast"] --> C["Compare"] --> D["Explain"] --> E["Group"]
```

| Step | What happens |
|:---:|:---|
| **Learn** | Builds a picture of normal logs and metrics |
| **Forecast** | Estimates the next metric values |
| **Compare** | Measures how far reality is from the estimate |
| **Explain** | Saves the logs, patterns, differences and model version behind each anomaly |
| **Group** | Combines related signs into one incident |

> [!IMPORTANT]
> Anomaly scores and cause confidence are **rough rules of thumb, not true probabilities**. Two things happening together does not prove one caused the other. The platform never fixes anything on its own.

## Quick start

### You need

- Docker Engine or Docker Desktop with **Compose v2**
- About **4 GB of free memory**
- Python 3.11+ (only to run tests or evaluation scripts yourself)

### Step 1: Download and set up

```bash
git clone https://github.com/anishsmit23/Grafana-ML-Forecasting-Model.git
cd Grafana-ML-Forecasting-Model
cp .env.example .env
```

On Windows PowerShell, use `copy .env.example .env` instead.

> [!WARNING]
> Open `.env` and **change the sample passwords** before starting.

### Step 2: Start

```bash
docker compose --env-file .env up --build -d
```

### Step 3: Open

| Service | Address |
|:---|:---|
| Grafana | http://localhost:3000 |
| API documentation | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Loki readiness | http://localhost:3100/ready |

Sign in to Grafana with the details in your `.env`. Ports are open only to your computer (`127.0.0.1`), and PostgreSQL is not exposed at all.

> [!NOTE]
> **Give it time to warm up.** Forecasts can start after six completed one-minute windows. Log Isolation Forest needs 200 windows by default. Older small-window settings still load for legacy fixtures and offline experiments. Forecasts become more useful as history grows.

## Try a failure

Make the payment service lose its database connections for 5 minutes:

```bash
curl -X POST http://localhost:8000/api/v1/simulations \
  -H 'Content-Type: application/json' \
  -d '{"scenario_id":"SIM-03","service":"payment-service","duration_seconds":300}'
```

**What you should see:**

1. The payment service logs connection errors.
2. Its error rate and active connections go up.
3. The ML worker notices the unusual logs and metrics.
4. Related anomalies are grouped into one incident with evidence.
5. The incident appears in Grafana and the API.

After warm-up, you can check this automatically:

```bash
python scripts/validate_detection.py
```

Scenarios `SIM-01` to `SIM-10` cover CPU, memory, database connections, traffic, slow queries, login, downtime, network, disk and worker backlog. See past runs at `GET /api/v1/simulations`.

## Dashboards

| Dashboard | What you can check |
|:---|:---|
| **System Overview** | Service health, resource use, requests, anomalies, incidents |
| **Log Anomalies** | Log volume, errors, patterns, scores, raw evidence |
| **Metric Forecasting** | Actual vs predicted values, ranges, differences, early warnings |
| **Incident Intelligence** | Timelines, affected services, likely causes, status history |
| **Model Health** | Model versions, test results, speed, failures, missing input |
| **Incident Demo** | Fixed synthetic window, source metadata, recent detections, forecast band |

### Incident Intelligence

![Correlated incidents and probable contributing causes in Grafana](docs/images/incident-investigation.png)

Shows incident counts, grouped anomaly volume, ranked causes, affected services and advice. It shows how the tool looks, not how accurate it is.

### Incident Demo

![Synthetic Incident Demo with source, recent detections, forecast band, and correlated incidents](docs/images/incident-demo.png)

Open **06 - Incident Demo (synthetic traffic)** in Grafana for a fixed demo time window. It shows the data source, recent detections, forecast range and grouped incidents. It does not show third-party raw logs or replay the true answers.

## REST API

| Method | Endpoint | Purpose |
|:---:|:---|:---|
| `GET` | `/health` | Health of API, database and worker |
| `GET` | `/api/v1/anomalies` | List and filter anomalies, page by page |
| `GET` | `/api/v1/anomalies/{id}` | Evidence for one anomaly |
| `GET` | `/api/v1/incidents` | List and filter incidents |
| `GET` | `/api/v1/incidents/{id}` | Incident details, anomalies, history |
| `PATCH` | `/api/v1/incidents/{id}` | Change incident status |
| `GET` | `/api/v1/forecasts` | Predicted values and ranges |
| `GET` | `/api/v1/models` | Model versions, settings, test results |
| `GET` / `POST` | `/api/v1/simulations` | List or start failure runs |
| `DELETE` | `/api/v1/simulations/active` | Stop the running scenario and close its record |
| `GET` | `/metrics` | API metrics for Prometheus |

**Incident status flow:** `open` → `investigating` → `resolved` → `closed`

## Project structure

```text
.
├── config/
│   ├── services.yaml              # Services, dependencies, metrics, ML settings
│   └── grafana/                   # Data sources, five dashboards, Incident Demo
├── deploy/                        # Docker, Alloy, Loki, Prometheus setup
├── docs/                          # Architecture, deployment, API, research, testing
├── scripts/                       # Evaluation and verification tools
├── src/predictive_observability/  # API, worker, ML, storage, gateway, payment, simulator
├── tests/                         # Offline unit and integration-style tests
├── docker-compose.yaml
└── pyproject.toml
```

## Settings and operations

| Where | What it controls |
|:---|:---|
| `config/services.yaml` | Service map, importance, PromQL, model choice, thresholds, history, forecast length, retraining, grouping |
| `.env` | Passwords, backend URLs, folders, worker interval, logging, checkout load |
| `GRAFANA_PORT`, `INTELLIGENCE_API_PORT`, `GATEWAY_PORT`, `PROMETHEUS_PORT`, `LOKI_PORT` | Optional host port changes for parallel test setups (internal ports stay the same) |

Docker volumes keep your data, incidents, models and worker state.

```bash
docker compose ps
docker compose logs -f ml-worker intelligence-api alloy
docker compose down                  # Stops and keeps your data
# docker compose down -v             # Warning: deletes all local demo data
```

## Development

```bash
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -e '.[dev]'

pytest
ruff check .
ty check src tests
python -m compileall -q src tests scripts
```

Check a running setup:

```bash
python scripts/smoke_test.py
python scripts/smoke_test.py --require-ml --timeout 600
```

For local API work, use `DATABASE_URL=sqlite:///./state/intelligence.db`. The API can start on its own, but the worker needs Loki and Prometheus.

## Documentation

| Build and run | Understand | Test |
|:---|:---|:---|
| [Deployment runbook](DEPLOYMENT.md) | [System architecture](docs/architecture.md) | [Testing guide](docs/testing.md) |
| [Deployment guide](docs/deployment.md) | [ML methods and research](docs/ml-research.md) | [Evaluation results](docs/evaluation-results.md) |
| [API reference](docs/api.md) | [Product requirements](docs/prd.md) | [Dataset management](docs/datasets.md) |
| [Database schema](docs/database-schema.md) | | |

## Limits and deployment status

- This is an **early working version (MVP)**, not a system that solves incidents by itself.
- It needs history to warm up, and it can raise false alarms or miss problems.
- It still needs testing on independent real-world workloads.
- **Not included by design:** Kubernetes, distributed tracing, cloud-based inference, AI-written (LLM) findings and automatic fixes.
- It runs locally only. There is **no verified hosted version or public URL**.

Before hosting it: use a small **x86 Ubuntu VPS** rather than Oracle ARM, patch Grafana, keep the API and backends private, expose only Grafana over HTTPS with a read-only role, and test the Incident Demo signed out from another connection. Hetzner or an equivalent provider is the simplest fit; AWS Lightsail is an alternative if you already use AWS. See the [deployment runbook](DEPLOYMENT.md) and `docs/reports/delivery-verification.json`.

## License

Licensed under either of

- Apache License, Version 2.0 ([LICENSE](LICENSE) / [LICENSE-APACHE](LICENSE-APACHE))
- MIT license ([LICENSE-MIT](LICENSE-MIT))

at your option.

---

## Evaluation scorecard

We report weak results too. **These are limited experiments, not proof of real-world performance.**

**Passed:** checked and passed. **Early:** early result. **Not proven:** target not established.

| Area | Headline result | Status |
|:---|:---|:---:|
| Code checks | pytest, Ruff, compile and type checks passed | **Passed** |
| Deployment | Compose, smoke checks (`--require-ml`) and 3 of 3 live Prometheus tests passed | **Passed** |
| Log detection (TraceBench) | Best F1 **0.6299**, with a high false alarm rate of **0.5872** | **Not proven** |
| Log detection (BGL) | A simple error count scored best: F1 **0.6184** | **Not proven** |
| Forecast ranges, normal traffic | ETS covered **0.9917** (aim: 0.95) | **Early** |
| Forecast ranges, during faults | ETS covered only **0.1083** | **Not proven** |
| Metric threshold (synthetic) | Held-out F1 **0.8889** | **Early** |
| Incident grouping | Exactly one correct incident in **70%** of cases | **Not proven** |

<details>
<summary><b>What do these words mean?</b></summary>
<br>

| Word | Meaning |
|:---|:---|
| **Precision** | Of all alarms raised, how many were real |
| **Recall** | Of all real problems, how many were caught |
| **F1** | One score that balances precision and recall (higher is better) |
| **FPR** | How often normal activity is wrongly flagged (lower is better) |
| **Coverage** | How often the real value fell inside the predicted range |

</details>

> [!CAUTION]
> **An earlier F1 score of 0.8061 has been withdrawn.** The test method was flawed: labels came from the log messages, the threshold used only normal data, and duplicate data overlapped. Do not quote that number. Results stay provisional until the [claim protocol](docs/testing.md#claim-protocol) is met.

<details>
<summary><b>TraceBench log detection (full table)</b></summary>
<br>

**How it was tested:** labels came from collection names (`AN_`/`COM_` = failure, `NM_` = normal). Identical data was kept in the same split. Thresholds were set on normal validation tasks plus one failure family, and final test families were never used for this. Five seeds (`20261221`–`20261225`) each sampled six failure families and six normal scenarios, with at most 100 tasks per scenario.

Values are mean ± standard deviation, weighted to the collection's failure share (143,556 of 370,323 tasks = 0.38765). Each report also has a `sampled` row.

| Model and features | Avg. precision | F1 | Recall | FPR | Recall @ 1% FPR | Recall @ 5% FPR |
|:---|---:|---:|---:|---:|---:|---:|
| Isolation Forest, event distribution | 0.5946 ± 0.1518 | 0.6299 ± 0.0671 | 0.8826 ± 0.0801 | 0.5872 ± 0.1060 | 0.1191 ± 0.1920 | 0.2003 ± 0.1634 |
| PCA reconstruction, log-scaled counts | 0.6112 ± 0.1908 | 0.5367 ± 0.1113 | 0.7688 ± 0.1378 | 0.7240 ± 0.2649 | 0.3414 ± 0.1806 | 0.3548 ± 0.1935 |
| Isolation Forest, log-scaled counts | 0.5000 ± 0.1361 | 0.5894 ± 0.0503 | 0.8129 ± 0.1076 | 0.6102 ± 0.2038 | 0.0323 ± 0.0457 | 0.1137 ± 0.1807 |
| PCA reconstruction, event distribution | 0.5483 ± 0.1700 | 0.5338 ± 0.0788 | 0.8414 ± 0.0991 | 0.8467 ± 0.1913 | 0.2690 ± 0.1658 | 0.3228 ± 0.1735 |

The committed report also includes the normal-only 95th-percentile baseline, threshold rule and values, duplicate checks, error-description shares and all five runs. **The target log F1 in the requirements is not established.**

</details>

<details>
<summary><b>BGL log detection (full table)</b></summary>
<br>

**How it was tested:** five seeds on the first 1,000,000 lines, using 100-line windows, a time-ordered 40/20/40 split and a Drain3 snapshot built from training data only. The test block has 3,898 normal and 102 failure windows (sampled failure share 0.0255). Values are weighted to the prefix failure share of 0.2673.

| Model and features | Avg. precision | F1 | Recall @ 1% FPR | Realized FPR @ 1% | Recall @ 5% FPR |
|:---|---:|---:|---:|---:|---:|
| Static error-count baseline | 0.7131 ± 0.0000 | 0.6184 ± 0.0000 | 0.4804 ± 0.0000 | 0.0282 ± 0.0000 | 0.7157 ± 0.0000 |
| PCA reconstruction, base + transitions | 0.7092 ± 0.0000 | 0.5390 ± 0.0000 | 0.4020 ± 0.0000 | 0.0018 ± 0.0000 | 0.5392 ± 0.0000 |
| PCA reconstruction, base | 0.5996 ± 0.0000 | 0.6058 ± 0.0000 | 0.1176 ± 0.0000 | 0.0021 ± 0.0000 | 0.2157 ± 0.0000 |
| Isolation Forest, base | 0.3631 ± 0.0048 | 0.5035 ± 0.0038 | 0.2098 ± 0.0159 | 0.2138 ± 0.0054 | 0.2098 ± 0.0159 |
| Isolation Forest, base + transitions | 0.4491 ± 0.0524 | 0.5691 ± 0.0113 | 0.2039 ± 0.0096 | 0.1382 ± 0.0072 | 0.2039 ± 0.0096 |
| Robust statistical baseline | 0.3482 ± 0.0000 | 0.5165 ± 0.0000 | 1.0000 ± 0.0000 | 0.6829 ± 0.0000 | 1.0000 ± 0.0000 |

BGL data changes over time, so this split is not i.i.d. **The target log F1 in the requirements is not established.**

</details>

<details>
<summary><b>Forecast ranges (synthetic backtest)</b></summary>
<br>

Rolling-origin backtest with 16 identical start points, a 15-step horizon and an untouched final holdout. Nominal range: 0.95.

| Method | Normal coverage | Normal width | Coverage during faults |
|:---|---:|---:|---:|
| Last value | 0.8792 | 14.3265 | 0.2917 |
| Seasonal naive | 0.9708 | 7.9785 | 0.0000 |
| ETS | 0.9917 | 12.3053 | 0.1083 |

**A forecast range is not a guarantee during a fault.** Per-step error, coverage, width and counts are in `docs/reports/synthetic-evaluation.json`.

</details>

<details>
<summary><b>Threshold, grouping and live checks</b></summary>
<br>

**Metric threshold:** set on a synthetic calibration block at `0.7330804636538342`, with held-out F1 0.8889. This shows the experiment can be repeated, not how it performs in real use. Source and split are recorded in `config/services.yaml` and the model records.

**Incident grouping:** this is a replay of the configuration, not a live injection test.

| Measure | Result |
|:---|---:|
| Top-1 cause accuracy | 1.0 (not independent evidence, as events come from the same settings the ranker uses) |
| Configured-signal recall | 0.9333 |
| Duplicate-incident rate | 0.30 |
| Exactly one target incident | 0.70 |

Changing weights by ±0.15 one at a time lowered top-1 accuracy to 0.80 (timing −0.15, dependency +0.15, signal diversity −0.15). The duplicate rate stayed at 0.30. The weights are not claimed to be robust in all cases, and the grouping target is unproven.

**Live checks:** in a controlled `SIM-03` run, the expected log and metric anomalies appeared. The incident was created before the expected metric anomalies were saved, and exact first-seen times were not recorded. Grouping stays provisional (`docs/reports/live-verification.json`). Three live Prometheus tests are opt-in and need a running Compose setup.

</details>

<details>
<summary><b>Run the evaluations yourself</b></summary>
<br>

```bash
# Synthetic forecasting, detection, conformal intervals, and correlation
python -m predictive_observability.evaluation \
  --output docs/reports/synthetic-evaluation.json

# Offline compact-subset run (no full dataset required)
python scripts/evaluate_tracebench_scenarios.py --seeds 5 \
  --output docs/reports/tracebench-subset-evaluation.json

# Full-data run, when the TraceBench files are available
python scripts/evaluate_tracebench_scenarios.py \
  --data-dir data/tracebench --event-keys data/preprocessed/eventId.json \
  --scenarios 6 --normal-scenarios 6 --max-tasks 100 --seeds 5 \
  --output docs/reports/tracebench-protocol-v2.json

# Checksum-verified BGL download, then five model seeds
python scripts/fetch_datasets.py bgl-full --data-dir data
python scripts/evaluate_bgl.py --max-lines 1000000 --seeds 5 \
  --output docs/reports/bgl-evaluation.json

# Ten scenarios x five repeats, plus +/-0.15 weight sensitivity
python scripts/benchmark_correlation.py --repeats 5 \
  --output docs/reports/correlation-benchmark.json \
  --sensitivity-output docs/reports/correlation-sensitivity.json
```

Reports are saved in `docs/reports/`. The full TraceBench run needs the event dictionary and task-ID collections. Large raw CSVs are not stored in Git. See [dataset management](docs/datasets.md).

</details>

No production F1, forecast accuracy or incident grouping target is claimed from these early experiments. More detail: [evaluation results](docs/evaluation-results.md) and [ML research](docs/ml-research.md).
