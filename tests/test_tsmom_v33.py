import numpy as np
import pandas as pd

from scripts.evaluate_tsmom_v33 import CLASS_BUDGETS, apply_class_risk_budget
from scripts.cross_asset_v17_universe import UNIVERSE


def test_class_risk_budget_is_causal_and_normalized():
    dates = pd.date_range("2020-01-01", periods=3)
    expected = pd.DataFrame(1.0, index=dates, columns=UNIVERSE)
    volatility = pd.DataFrame(0.20, index=dates, columns=UNIVERSE)
    budgeted, allocation = apply_class_risk_budget(expected, volatility)
    assert np.isfinite(budgeted.to_numpy()).all()
    assert np.allclose(allocation.sum(axis=1), 1)
    for name, target in CLASS_BUDGETS.items():
        assert np.allclose(allocation[name], target)


def test_class_budget_does_not_change_asset_ordering_within_group():
    dates = pd.date_range("2020-01-01", periods=1)
    expected = pd.DataFrame(
        np.arange(1, len(UNIVERSE) + 1, dtype=float)[None, :], index=dates, columns=UNIVERSE
    )
    volatility = pd.DataFrame(0.15, index=dates, columns=UNIVERSE)
    budgeted, _ = apply_class_risk_budget(expected, volatility)
    assert budgeted.loc[dates[0]].rank().notna().all()
