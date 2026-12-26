"""Compare a compact-fixture evaluator run with a reviewed golden report."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from predictive_observability.tracebench_evaluation import run_bounded_evaluation

GOLDEN_PATH = Path("docs/reports/tracebench-subset-golden.json")
METRIC_NAMES = (
    "isolation_forest_log1p",
    "pca_reconstruction_log1p",
)
METRIC_FIELDS = (
    "average_precision",
    "f1",
    "precision",
    "recall",
    "false_positive_rate",
    "threshold",
)
TOLERANCES = {
    "average_precision": 1e-9,
    "f1": 1e-9,
    "precision": 1e-9,
    "recall": 1e-9,
    "false_positive_rate": 1e-9,
    "threshold": 1e-9,
}


def stable_input_hash(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted((root / "tracebench").glob("*/event.csv")):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    for name in ("eventId.json", "normal_taskId.json", "failure_taskId.json"):
        path = root / "preprocessed" / name
        digest.update(name.encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def stable_report(report: dict[str, Any], input_hash: str) -> dict[str, Any]:
    """Keep only reviewed stable fields; timestamps and paths are excluded."""
    run = report
    return {
        "input_sha256": input_hash,
        "random_seed": run["random_seed"],
        "protocol": {
            "version": run["protocol"]["version"],
            "label_source": run["protocol"]["label_source"],
            "normal_split_unit": run["protocol"]["normal_split_unit"],
            "threshold_rule": run["protocol"]["threshold_rule"],
            "baseline_rule": run["protocol"]["baseline_rule"],
        },
        "split": {
            key: run["split"][key]
            for key in (
                "train_normal",
                "validation_normal",
                "test_normal",
                "calibration_failure",
                "test_failure",
                "failure_families_calibration",
                "failure_families_test",
                "unique_normal_vectors",
                "duplicate_normal_vectors",
                "largest_hash_group",
            )
        },
        "metrics": {
            name: {
                field: run["metrics"][name]["calibrated"][field]
                for field in METRIC_FIELDS
            }
            for name in METRIC_NAMES
        },
    }


def compare(golden: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    errors = []
    for key in ("input_sha256", "random_seed", "protocol", "split"):
        if golden[key] != actual[key]:
            errors.append(f"{key}: expected {golden[key]!r}, got {actual[key]!r}")
    for name in METRIC_NAMES:
        for field in METRIC_FIELDS:
            expected = golden["metrics"][name][field]
            observed = actual["metrics"][name][field]
            tolerance = TOLERANCES[field]
            if abs(observed - expected) > tolerance:
                errors.append(
                    f"metrics.{name}.{field}: expected {expected} +/- {tolerance}, got {observed}"
                )
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/tracebench-subset"))
    parser.add_argument("--golden", type=Path, default=GOLDEN_PATH)
    parser.add_argument("--actual", type=Path)
    parser.add_argument("--seed", type=int, default=20261221)
    parser.add_argument("--write-golden", action="store_true")
    args = parser.parse_args()
    actual_report = (
        json.loads(args.actual.read_text())
        if args.actual
        else run_bounded_evaluation(
            args.data_dir / "tracebench",
            args.data_dir / "preprocessed" / "eventId.json",
            seed=args.seed,
            max_scenarios=4,
            max_normal_scenarios=4,
            max_tasks_per_scenario=30,
        )
    )
    stable = stable_report(actual_report, stable_input_hash(args.data_dir))
    if args.write_golden:
        args.golden.parent.mkdir(parents=True, exist_ok=True)
        args.golden.write_text(json.dumps(stable, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {args.golden}")
        return
    golden = json.loads(args.golden.read_text())
    errors = compare(golden, stable)
    if errors:
        raise SystemExit("Golden report mismatch:\n" + "\n".join(errors))
    print("Golden report matches reviewed stable fields")


if __name__ == "__main__":
    main()