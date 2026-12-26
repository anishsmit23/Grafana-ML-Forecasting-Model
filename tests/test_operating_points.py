import numpy as np

from predictive_observability.bgl_evaluation import parse_bgl_line
from predictive_observability.evaluation import (
    evaluate_false_positive_budget,
    threshold_for_false_positive_budget,
)
from predictive_observability.tracebench_evaluation import evaluate_detector


def test_budget_cutoff_is_selected_on_calibration_not_test():
    calibration_actual = [0] * 100 + [1] * 5
    calibration_scores = list(range(100)) + [90, 91, 92, 93, 94]
    selected = threshold_for_false_positive_budget(calibration_actual, calibration_scores, 0.05)
    assert selected["score_cutoff"] == 94
    result = evaluate_false_positive_budget(
        calibration_actual,
        calibration_scores,
        [0, 0, 1, 1],
        [90, 99, 95, 50],
        0.05,
    )
    assert result["observed_false_positive_rate"] == 0.5
    assert result["recall"] == 0.5
    assert result["calibration_normal_count"] == 100


def test_detector_reports_realized_fpr_for_both_budgets():
    result = evaluate_detector(
        "demo",
        np.array([0.1, 0.2, 0.3]),
        np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]),
        np.array([0.8, 0.9]),
        np.array([0.9]),
        np.array([0.1, 0.9]),
        np.array([0.8, 0.95]),
    )
    for method in ("calibrated", "normal_only_baseline"):
        for key in ("recall_at_1_percent_fpr", "recall_at_5_percent_fpr"):
            assert "observed_false_positive_rate" in result[method][key]
            assert "score_cutoff" in result[method][key]
            assert "recall" in result[method][key]


def test_bgl_label_is_returned_separately_from_model_record():
    line = "KERNDTLB 1117838570 2005.06.03 node 1 node RAS KERNEL SEVERE data TLB error interrupt"
    parsed = parse_bgl_line(line, 0, 100)
    assert parsed is not None
    record, label = parsed
    assert label == "KERNDTLB"
    assert record.labels == {}
    assert record.level == "ERROR"
    assert "bgl_label" not in record.model_dump_json()
    assert record.message == "data TLB error interrupt"
    assert record.labels == {}
