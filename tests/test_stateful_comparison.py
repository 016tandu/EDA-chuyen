import numpy as np

from scripts.compare_stateful_features import equal_value


def test_comparison_distinguishes_missing_values_and_numeric_tolerance():
    assert equal_value(None, np.nan)
    assert not equal_value(0, None)
    assert equal_value(1.0000001, 1.0)
    assert not equal_value("visa", "mastercard")
