import copy
import json
from pathlib import Path

from predictive_observability.tracebench_evaluation import run_bounded_evaluation
from scripts.check_golden_report import compare, stable_input_hash, stable_report


def test_compact_fixture_matches_reviewed_golden():
    root = Path("data/tracebench-subset")
    report = run_bounded_evaluation(
        root / "tracebench",
        root / "preprocessed" / "eventId.json",
        seed=20261221,
        max_scenarios=4,
        max_normal_scenarios=4,
        max_tasks_per_scenario=30,
    )
    actual = stable_report(report, stable_input_hash(root))
    golden = json.loads(Path("docs/reports/tracebench-subset-golden.json").read_text())
    assert compare(golden, actual) == []


def test_golden_comparison_fails_on_changed_stable_field():
    golden = json.loads(Path("docs/reports/tracebench-subset-golden.json").read_text())
    changed = copy.deepcopy(golden)
    changed["split"]["test_normal"] += 1
    errors = compare(golden, changed)
    assert any("split" in error for error in errors)


def test_golden_comparison_uses_numeric_tolerances():
    golden = json.loads(Path("docs/reports/tracebench-subset-golden.json").read_text())
    changed = copy.deepcopy(golden)
    changed["metrics"]["isolation_forest_log1p"]["f1"] += 1e-6
    assert any("isolation_forest_log1p.f1" in error for error in compare(golden, changed))
