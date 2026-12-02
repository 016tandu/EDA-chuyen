import numpy as np

from scripts.explore_student_tradeoffs import FEATURE_SETS, evaluate_threshold


def test_threshold_reports_captured_fraud_and_legitimate_flags():
    summary = evaluate_threshold(
        np.array([0, 1, 0, 1]), np.array([0.9, 0.8, 0.3, 0.1]), 0.8
    )
    assert summary["flagged_total"] == 2
    assert summary["fraud_flagged"] == 1
    assert summary["fraud_flagged_pct"] == 50
    assert summary["legitimate_flagged"] == 1
    assert summary["legitimate_flagged_pct"] == 50


def test_observable_feature_set_has_no_anonymous_history_or_relative_clock():
    assert not set(FEATURE_SETS["observable_current_only"]) & {
        "card_freq", "card1_amt_mean", "card1_amt_std", "hour_of_day", "day_of_week",
    }
