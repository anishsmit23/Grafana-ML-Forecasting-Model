# Production Deployment Runbook

This repository is deployment-ready as an application, but **no public deployment is claimed until it is tested at its actual URL**. Follow this runbook rather than exposing the development stack directly.

## 1. What gets deployed

The stack remains:

```text
Demo services -> Alloy -> Loki
Demo services -> Prometheus
Loki + Prometheus -> Python ML worker -> PostgreSQL
PostgreSQL -> Intelligence API -> Grafana (synthetic Incident Demo)
```

Production exposure is restricted to **Grafana over HTTPS**. API, gateway, Loki, Prometheus, PostgreSQL, Alloy, and replay services stay private. The replay service is never required for the normal deployment.

## 2. Prerequisites and hosting choice

**Recommended default: one small x86 Ubuntu VPS** with Docker Engine and Compose v2, about 4 GB RAM, and persistent storage. This is simpler and usually less expensive than maintaining an ARM-specific build.

Choose a provider based on what you already have:

| Option | Best for | Trade-off |
|:---|:---|:---|
| **Small x86 VPS (Hetzner or equivalent)** | Full Docker Compose stack with persistent volumes | You manage the VM, firewall, backups, and upgrades |
| **AWS Lightsail x86** | You already use AWS | Higher entry cost than many small VPS providers |
| **Fly.io / Render with persistent storage** | You prefer managed containers | More complex storage/private-network setup; not free |
| **Local machine + secure tunnel** | No server cost for a demo | Your machine must stay online; not a hosted production service |

Do not choose Oracle A1/ARM for this deployment. If ARM is later required, treat it as a separate porting project and verify the native image first. Prices and free-tier terms change, so confirm the provider's current plan before creating anything.

- Ubuntu VM with Docker Engine and Compose v2.
- Native architecture verified before building (`uname -m`). The supported default is x86_64.
- DNS name for Grafana and a way to terminate HTTPS.
- Production secrets stored outside Git. Never commit `.env` or credentials.
- Outbound access to pull container images.
- Local/CI verification completed: pytest, Ruff, `ty`, Compose validation, and smoke test.

## 3. Local release verification

Run these checks before creating the deployment bundle:

```bash
python -m pip install -e '.[dev]'
python -m pytest -q
ruff check .
ty check src tests
python -m compileall -q src tests scripts
docker compose --env-file .env.example config --quiet
python scripts/evaluate_tracebench_scenarios.py --seeds 1 --output reports/tracebench-subset-ci.json
python scripts/check_golden_report.py
```

Expected offline checks must pass. Dataset-dependent integration tests that require the live stack are opt-in and must not be silently skipped in release evidence.

## 4. Prepare the VM

```bash
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-v2 git
sudo usermod -aG docker "$USER"
# Log out/in or start a new shell before using Docker.
```

Clone the repository and configure secrets:

```bash
git clone <your-repository-url> Grafana-ML-Forecasting-Model
cd Grafana-ML-Forecasting-Model
cp .env.example .env
chmod 600 .env
```

Edit `.env` and replace **both** `change-me-local-only` passwords and any other local-only credentials. Use unique production passwords. Do not commit this file.

Verify that the VM is x86_64 before building:

```bash
uname -m
# Expected for the default deployment: x86_64
```

## 5. Patch and validate Grafana before exposure

The repository pins the demo image in `docker-compose.yaml`. Before public exposure, change the Grafana image to a currently supported, security-reviewed version approved by your deployment policy, then run the complete stack and dashboard checks. Do not treat an unpatched pinned demo image as production-safe.

```bash
docker compose --env-file .env.example config --quiet
docker compose --env-file .env up --build -d
docker compose ps
python scripts/smoke_test.py --require-ml --timeout 600
```

Confirm all containers are healthy, the worker has fresh forecasts, and the API health endpoint responds:

```bash
curl -fsS http://localhost:8000/health
```

## 6. Private service and public-demo configuration

1. Keep PostgreSQL, Loki, Prometheus, API, gateway, and replay bound to private interfaces only. Do not publish their ports on the VM.
2. Give Grafana a **dedicated read-only database role** with access limited to the synthetic demo data. Do not use the application writer credentials for public Grafana access.
3. Share only **06 - Incident Demo (synthetic traffic)** externally. Do not enable global anonymous authentication. Prefer authenticated read-only access for a small set of reviewers.
4. Do not expose replay ground truth, third-party raw logs, source datasets, API credentials, model artifacts, or incident-management write endpoints.
5. Put Grafana behind an HTTPS reverse proxy (for example, Caddy or Nginx). Only the proxy’s public 80/443 listener should be exposed; the Grafana container remains private to the proxy network.

Example proxy behavior:

```text
Internet -> HTTPS reverse proxy -> private Grafana:3000
                                 -> no public API/Loki/Prometheus/PostgreSQL ports
```

## 7. Smoke and security verification

Run locally on the VM:

```bash
python scripts/smoke_test.py --require-ml --timeout 600
python scripts/benchmark_live.py --duration 60 --wait 300 --poll 10 --require-metrics \
  --output docs/reports/live-benchmark-sim03.json
python scripts/benchmark_live.py --no-fault --duration 1 --wait 2 --poll 1 \
  --output docs/reports/live-no-fault-control.json
```

Then verify from **another network/device or an isolated browser profile**:

- Open the HTTPS Incident Demo URL signed out.
- Confirm only the intended synthetic demo is visible.
- Confirm API, Loki, Prometheus, PostgreSQL, and replay ports are unreachable publicly.
- Confirm no raw third-party logs, labels, credentials, or ground-truth sidecars are exposed.
- Record a labeled walkthrough and save screenshots plus the actual URL and measured latency. Do not publish a URL that has not passed these checks.

## 8. Rollback and state management

```bash
docker compose down              # preserves named volumes
# Restore the previous known-good image/configuration and run:
docker compose up -d
```

Before any destructive reset, export the database and required model state. Do not run `docker compose down -v` on a system containing evidence or production history.

## 9. Evidence to hand back

Record in the release report:

- Commit SHA and VM architecture.
- Exact build/start commands and Grafana image version.
- Tests run, skipped checks, and reasons.
- `docs/reports/live-benchmark-sim03.json` and no-fault control results.
- Public HTTPS URL only after signed-out verification.
- Screenshots or a labeled recording and measured detection/delivery delays.
- Remaining limitations, including the uncompleted ten-scenario, five-repeat live benchmark.

No public deployment is considered complete until these checks pass on the actual target.
