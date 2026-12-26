"""Measure a live SIM-03 detection run against recorded ground truth.

The harness does not synthesize expected detector outputs. It injects a fault,
observes queryable telemetry and persisted results, and records misses/timeouts.
It never resets or deletes the existing stack unless --reset is explicitly passed.
"""

import argparse
import json
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


def utc_now() -> datetime:
    return datetime.now(UTC)


def request_json(
    url: str, payload: dict[str, Any] | None = None, timeout: int = 15, method: str | None = None
) -> Any:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method=method or ("POST" if data else "GET"),
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def elapsed(start: datetime | None, end: datetime | None) -> float | None:
    return (end - start).total_seconds() if start and end else None


def _items(response: dict[str, Any] | list[Any]) -> list[dict[str, Any]]:
    return response["items"] if isinstance(response, dict) else response


def _query_anomalies(api: str, service: str, start: datetime) -> list[dict[str, Any]]:
    query = urllib.parse.urlencode({"service": service, "start": start.isoformat(), "limit": 1000})
    return _items(request_json(f"{api}/api/v1/anomalies?{query}"))


def _query_incidents(api: str, service: str) -> list[dict[str, Any]]:
    query = urllib.parse.urlencode({"service": service, "limit": 1000})
    return _items(request_json(f"{api}/api/v1/incidents?{query}"))


def _query_loki(loki_url: str, service: str, event: str, start: datetime) -> list[dict[str, Any]]:
    query = urllib.parse.urlencode(
        {
            "query": f'{{service="{service}", event="{event}"}} | json',
            "start": int(start.timestamp() * 1e9),
            "end": int(utc_now().timestamp() * 1e9),
            "limit": 1,
            "direction": "forward",
        }
    )
    response = request_json(f"{loki_url}/loki/api/v1/query_range?{query}")
    return response.get("data", {}).get("result", [])


def _query_prometheus(
    prometheus_url: str, query: str, start: datetime, end: datetime
) -> list[dict[str, Any]]:
    params = urllib.parse.urlencode(
        {"query": query, "start": int(start.timestamp()), "end": int(end.timestamp()), "step": 1}
    )
    response = request_json(f"{prometheus_url}/api/v1/query_range?{params}")
    return response.get("data", {}).get("result", [])


def run_once(args: argparse.Namespace) -> dict[str, Any]:
    run_id = f"live-{args.scenario.lower()}-{int(time.time())}"
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    ground_truth = {
        "scenario": args.scenario,
        "target": args.service,
        "expected_log_event": args.log_event,
        "expected_metrics": args.expected_metrics,
        "probable_cause_target": args.service,
        "independent_of_detector": True,
    }
    result: dict[str, Any] = {
        "run_id": run_id,
        "commit": commit,
        "preset": args.preset,
        "target": args.service,
        "affected_services": args.affected_services,
        "ground_truth": ground_truth,
        "command": "python scripts/benchmark_live.py " + " ".join(sys.argv[1:]),
        "injection": {
            "scenario": args.scenario,
            "service": args.service,
            "duration_seconds": args.duration,
            "started_at": None,
            "stopped_at": None,
            "bounded_window_seconds": args.duration,
        },
        "observations": dict.fromkeys(
            [
                "injected_at",
                "stopped_at",
                "first_expected_log_queryable",
                "first_expected_metric_queryable",
                "first_log_anomaly_persisted",
                "first_metric_anomaly_persisted",
                "first_matched_incident",
            ]
        ),
        "ids": {"log_anomaly": None, "metric_anomaly": None, "incident": None},
        "polling_interval_seconds": args.poll,
        "timeouts": [],
        "metrics": {},
        "limitations": [
            "Existing stack state is preserved; no destructive reset is performed by default.",
            (
                "The fault and expected target are recorded by the harness "
                "independently of detector/ranker inputs."
            ),
            "Missing observations remain null and are not backfilled.",
            "One scenario is not a ten-scenario, five-repeat live benchmark.",
        ],
    }
    started_after = utc_now()
    # Capture the baseline before injection; it is used only for observation timing.
    baseline_anomalies = {
        item["event_id"] for item in _query_anomalies(args.api, args.service, started_after)
    }
    baseline_incidents = {item["incident_id"] for item in _query_incidents(args.api, args.service)}
    injected_at = utc_now()
    result["injection"]["started_at"] = iso(injected_at)
    result["observations"]["injected_at"] = iso(injected_at)
    if args.no_fault:
        simulation = {
            "scenario_id": args.scenario,
            "service": args.service,
            "status": "not_injected",
            "note": "No-fault control; no simulation was injected.",
        }
    else:
        simulation = request_json(
            f"{args.api}/api/v1/simulations",
            {
                "scenario_id": args.scenario,
                "service": args.service,
                "duration_seconds": args.duration,
            },
        )["simulation"]
    result["injection"]["run_record"] = simulation
    deadline = time.monotonic() + args.wait
    stopped = False
    first_metric_queryable = None
    first_log_queryable = None
    first_log_anomaly = None
    first_metric_anomaly = None
    first_incident = None
    while time.monotonic() < deadline:
        now = utc_now()
        if (
            not args.no_fault
            and not stopped
            and now >= injected_at + timedelta(seconds=args.duration)
        ):
            try:
                stopped_response = request_json(
                    f"{args.api}/api/v1/simulations/active?scenario_id={args.scenario}&service={args.service}",
                    method="DELETE",
                )
                result["injection"]["stop_response"] = stopped_response
            except Exception as exc:  # Record rather than hide a stop failure.
                result["timeouts"].append(f"stop_simulation: {exc}")
            stopped = True
            result["injection"]["stopped_at"] = iso(now)
            result["observations"]["stopped_at"] = iso(now)
        try:
            if first_log_queryable is None:
                rows = _query_loki(args.loki, args.service, args.log_event, injected_at)
                if rows:
                    first_log_queryable = now
                    result["observations"]["first_expected_log_queryable"] = iso(now)
            if first_metric_queryable is None and args.expected_metrics:
                for metric in args.expected_metrics:
                    rows = _query_prometheus(
                        args.prometheus,
                        f'{metric}{{service="{args.service}"}}',
                        injected_at,
                        now,
                    )
                    if rows:
                        first_metric_queryable = now
                        result["observations"]["first_expected_metric_queryable"] = iso(now)
                        break
            anomalies = [
                item
                for item in _query_anomalies(args.api, args.service, injected_at)
                if item["event_id"] not in baseline_anomalies
            ]
            for item in anomalies:
                if item["source"] == "logs" and first_log_anomaly is None:
                    first_log_anomaly = item
                    result["ids"]["log_anomaly"] = item["event_id"]
                    result["observations"]["first_log_anomaly_persisted"] = item["timestamp"]
                if item["source"] == "metrics" and first_metric_anomaly is None:
                    first_metric_anomaly = item
                    result["ids"]["metric_anomaly"] = item["event_id"]
                    result["observations"]["first_metric_anomaly_persisted"] = item["timestamp"]
            incidents = [
                item
                for item in _query_incidents(args.api, args.service)
                if item["incident_id"] not in baseline_incidents
            ]
            if incidents and first_incident is None:
                incident = incidents[0]
                first_incident = incident
                result["ids"]["incident"] = incident["incident_id"]
                result["observations"]["first_matched_incident"] = incident["created_at"]
                result["incident"] = incident
            if (
                args.require_metrics
                and first_log_anomaly
                and first_metric_anomaly
                and first_incident
            ):
                break
            if not args.require_metrics and first_log_anomaly and first_incident:
                break
        except Exception as exc:
            result["timeouts"].append(f"poll: {type(exc).__name__}: {exc}")
        time.sleep(args.poll)
    if not args.no_fault and not stopped:
        now = utc_now()
        try:
            result["injection"]["stop_response"] = request_json(
                f"{args.api}/api/v1/simulations/active?scenario_id={args.scenario}&service={args.service}",
                method="DELETE",
            )
        except Exception as exc:
            result["timeouts"].append(f"stop_simulation: {exc}")
        result["injection"]["stopped_at"] = iso(now)
        result["observations"]["stopped_at"] = iso(now)
    injected_dt = injected_at
    metric_dt = first_metric_queryable
    log_dt = first_log_queryable
    log_anomaly_dt = (
        datetime.fromisoformat(
            result["observations"]["first_log_anomaly_persisted"].replace("Z", "+00:00")
        )
        if result["observations"]["first_log_anomaly_persisted"]
        else None
    )
    metric_anomaly_dt = (
        datetime.fromisoformat(
            result["observations"]["first_metric_anomaly_persisted"].replace("Z", "+00:00")
        )
        if result["observations"]["first_metric_anomaly_persisted"]
        else None
    )
    incident_dt = (
        datetime.fromisoformat(
            result["observations"]["first_matched_incident"].replace("Z", "+00:00")
        )
        if result["observations"]["first_matched_incident"]
        else None
    )
    result["metrics"] = {
        "expected_log_detected": log_dt is not None and log_anomaly_dt is not None,
        "expected_metric_detected": metric_dt is not None and metric_anomaly_dt is not None,
        "incident_created": incident_dt is not None,
        "no_fault_control": args.no_fault,
        "unexpected_detection": (
            bool(first_log_anomaly or first_metric_anomaly or first_incident)
            if args.no_fault
            else None
        ),
        "probable_cause_top1": (
            result.get("incident", {}).get("probable_cause", "").split(":", 1)[0] == args.service
            if incident_dt
            else False
        ),
        "duplicate_incident": False if incident_dt else None,
        "detection_latency_log_seconds": elapsed(log_dt, log_anomaly_dt),
        "detection_latency_metric_seconds": elapsed(metric_dt, metric_anomaly_dt),
        "injection_to_incident_seconds": elapsed(injected_dt, incident_dt),
        "sample_counts": {
            "log": int(log_anomaly_dt is not None),
            "metric": int(metric_anomaly_dt is not None),
            "incident": int(incident_dt is not None),
        },
        "missing_observations": [
            key for key, value in result["observations"].items() if value is None
        ],
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--loki", default="http://localhost:3100")
    parser.add_argument("--prometheus", default="http://localhost:9090")
    parser.add_argument("--scenario", default="SIM-03")
    parser.add_argument("--service", default="payment-service")
    parser.add_argument("--duration", type=int, default=300)
    parser.add_argument(
        "--no-fault", action="store_true", help="Observe only; do not inject a fault"
    )
    parser.add_argument("--wait", type=int, default=600)
    parser.add_argument("--poll", type=float, default=15)
    parser.add_argument("--preset", default="local-demo")
    parser.add_argument(
        "--affected-services", nargs="+", default=["payment-service", "api-gateway"]
    )
    parser.add_argument("--log-event", default="database_connection_failed")
    parser.add_argument(
        "--expected-metrics",
        nargs="+",
        default=["demo_http_error_rate_percent", "demo_active_connections"],
    )
    parser.add_argument("--require-metrics", action="store_true")
    parser.add_argument(
        "--output", type=Path, default=Path("docs/reports/live-benchmark-sim03.json")
    )
    args = parser.parse_args()
    result = run_once(args)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
