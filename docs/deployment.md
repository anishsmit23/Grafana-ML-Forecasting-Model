# Deployment Guide

For the complete production runbook, see [DEPLOYMENT.md](../DEPLOYMENT.md). It covers VM preparation, secret handling, Grafana patching, private services, HTTPS exposure, rollback, and signed-out verification.

The recommended hosting default is a small **x86 Ubuntu VPS** rather than Oracle ARM. Hetzner or an equivalent provider is usually the simplest fit for this multi-service, persistent-volume stack. AWS Lightsail is an alternative if you already use AWS. Managed containers (Fly.io/Render) are possible but require more storage and private-network work; a local machine with a secure tunnel is suitable only for a temporary demo.

## Local verification

```bash
python -m pytest -q
ruff check .
ty check src tests
docker compose --env-file .env.example config --quiet
docker compose --env-file .env up --build -d
python scripts/smoke_test.py --require-ml --timeout 600
```

Grafana is at http://localhost:3000. The dedicated **06 - Incident Demo (synthetic traffic)** dashboard has a fixed demonstration window and shows source metadata, recent detections, forecast band, and correlated incidents.

## Opt-in replay

The replay service is separate from the live demo. It binds only to loopback and never changes the live dashboards.

```bash
docker compose -f docker-compose.yaml -f compose.replay.yaml up --build -d replay-endpoint
python scripts/replay_logs.py --endpoint http://localhost:8082/replay
```

The default `data/replay-fixture.jsonl` is an original Apache-2.0 synthetic fixture. Its ground-truth sidecar is private harness metadata and is not sent to the dashboard. A third-party BGL file requires an explicit local SHA-256 match:

```bash
python scripts/replay_logs.py --fixture /path/to/BGL.log \
  --verify-bgl-sha256 <verified-local-sha256>
```

Do not expose the replay endpoint or publish third-party raw payloads.

## Public deployment status

There is no verified hosted deployment yet. Before claiming a public URL:

1. Provision one Ubuntu VM and verify the native architecture build.
2. Upgrade the pinned Grafana image and verify it against the local stack.
3. Keep API, gateway, Loki, Prometheus, PostgreSQL, and replay services private.
4. Expose only Grafana through HTTPS with a dedicated read-only database role and only the synthetic Incident Demo shared externally. Do not enable global anonymous access.
5. Test the complete stack locally and test each panel signed out from another connection.
6. Record a labeled walkthrough as fallback and publish only that verified URL.

## Requirements

- Docker Engine/Desktop with Compose v2.
- Approximately 4 GB available memory for the local stack; actual use depends on telemetry retention and model selection.
- Linux/macOS are the PRD targets. Docker Desktop on Windows is supported for development. Host-level CPU/memory metrics are intentionally simulated rather than collected from the host.

## Start

```bash
cp .env.example .env
# Edit .env: replace both change-me-local-only passwords.
docker compose --env-file .env up --build -d
docker compose ps
python scripts/smoke_test.py
```

Open Grafana at `http://localhost:3000`, using the configured admin credentials. API documentation is at `http://localhost:8000/docs`. Prometheus is at `http://localhost:9090`. Host ports bind to `127.0.0.1`; PostgreSQL and Alloy have no host port.

The gateway is available at `http://localhost:8081`; try a real checkout with `curl -X POST http://localhost:8081/api/checkout -H 'Content-Type: application/json' -d '{"amount_cents":2500}'`. The gateway forwards it to payment, and each service records a row in its own PostgreSQL checkout table. For parallel test deployments, override `GRAFANA_PORT`, `INTELLIGENCE_API_PORT`, `GATEWAY_PORT`, `PROMETHEUS_PORT`, and `LOKI_PORT` rather than changing internal service URLs.

Wait for at least six complete one-minute metric/log windows before expecting ML events. Forecasts and model records can be checked directly:

```bash
curl 'http://localhost:8000/api/v1/models'
curl 'http://localhost:8000/api/v1/forecasts?service=payment-service&metric=cpu_usage_percent'
```

## Failure scenarios

| ID | Scenario name | Suggested service |
|---|---|---|
| SIM-01 | CPU-intensive workload | payment-service |
| SIM-02 | Memory spike | payment-service |
| SIM-03 | Database connection failures | database or payment-service |
| SIM-04 | Traffic surge | api-gateway |
| SIM-05 | Slow database queries | database |
| SIM-06 | Authentication failures | auth-service |
| SIM-07 | Service downtime | payment-service |
| SIM-08 | Network degradation | api-gateway |
| SIM-09 | Disk growth | database |
| SIM-10 | Worker backlog | background-worker |

```bash
curl -X POST http://localhost:8000/api/v1/simulations \
  -H 'Content-Type: application/json' \
  -d '{"scenario_id":"SIM-05","service":"database","duration_seconds":300}'
curl http://localhost:8000/api/v1/simulations
curl 'http://localhost:8000/api/v1/incidents?status=open'
```

For a correlated demonstration, inject slow queries on `database`, then database connection failures on `payment-service` within the two-minute correlation window.

## Configuration

`config/services.yaml` controls topology, criticality, PromQL, model per metric, aggregation/history/horizon, confidence, thresholds, contamination, retraining, correlation window, and scenarios. `.env` controls credentials, URLs, directories, log level, worker interval, and checkout load/failure settings. Do not commit `.env`.

Stop an active failure and close its ground-truth run with `curl -X DELETE 'http://localhost:8000/api/v1/simulations/active?scenario_id=SIM-03&service=payment-service'`. Gateway/payment accept all ten scenarios; real PostgreSQL connection failures and `pg_sleep` slow queries are used for SIM-03/SIM-05, while other switches publish explicit injected-failure telemetry.

The worker needs enough observations for the selected model. ARIMA is available but is not the default for local resource reasons. Any fit/promotion failure falls back to seasonal naive where possible and is visible in worker logs/model evaluation.

## Persistent state and shutdown

```bash
docker compose down              # retains all named volumes
docker compose up -d             # incidents/models remain
docker compose down -v           # permanently deletes all local state
```

Volumes: PostgreSQL, Loki, Prometheus, Grafana, Alloy positions, shared demo logs, model artifacts, and ML state.

## Troubleshooting

- **No Loki logs:** inspect `docker compose logs alloy`; verify demo files exist and `/ready` on Loki. Alloy preserves original JSON and labels `service`, `level`, `event`, and `environment`.
- **No forecasts:** check Prometheus targets, worker logs, and `ml_input_data_points`; six aligned observations are required.
- **No incidents:** isolated informational/low/medium events may intentionally remain individual anomalies. High/critical or correlated qualifying events create incidents.
- **Postgres authentication errors:** recreate the database volume after changing initial credentials, or update the existing role consistently. Never delete a volume with needed history.
- **Stale dashboards:** Grafana provisioning reloads every ten seconds. Validate JSON with `python scripts/generate_dashboards.py` and `pytest tests/test_configuration.py`.
- **Backend temporarily unavailable:** restore Loki/Prometheus/PostgreSQL; subsequent worker iterations retry. Collection and ML remain independent.
