import numpy as np
import pandas as pd

from backtest.dual_momentum import (
    DualMomentumConfig,
    excess_momentum,
    run_dual_momentum,
    target_from_score,
)


def test_target_uses_positive_top_three_and_bil_for_unused_thirds():
    score = pd.Series({"SPY": 0.4, "QQQ": 0.2, "GLD": -0.1, "IEF": np.nan, "BIL": 0.0})
    target = target_from_score(score, DualMomentumConfig())
    assert np.isclose(target["SPY"], 1 / 3)
    assert np.isclose(target["QQQ"], 1 / 3)
    assert np.isclose(target["BIL"], 1 / 3)
    assert target["GLD"] == 0
    assert target.ge(0).all()
    assert np.isclose(target.sum(), 1)


def test_future_prices_do_not_change_prior_scores():
    index = pd.bdate_range("2018-01-02", periods=330)
    close = pd.DataFrame({
        "SPY": 100 * np.exp(np.arange(len(index)) * 0.001),
        "QQQ": 100 * np.exp(np.arange(len(index)) * 0.0005),
        "BIL": 100 * np.exp(np.arange(len(index)) * 0.0001),
    }, index=index)
    cutoff = index[-21]
    original = excess_momentum(close, DualMomentumConfig()).loc[:cutoff]
    changed = close.copy()
    changed.loc[changed.index > cutoff, "SPY"] *= 4
    revised = excess_momentum(changed, DualMomentumConfig()).loc[:cutoff]
    pd.testing.assert_frame_equal(original, revised)


def test_month_end_decision_executes_at_next_close_and_earns_after_execution():
    index = pd.bdate_range("2017-01-02", periods=330)
    close = pd.DataFrame({
        "SPY": 100 * np.exp(np.arange(len(index)) * 0.002),
        "QQQ": 100 * np.exp(np.arange(len(index)) * 0.001),
        "GLD": 100 * np.exp(np.arange(len(index)) * 0.0008),
        "BIL": 100 * np.exp(np.arange(len(index)) * 0.0001),
    }, index=index)
    daily, weights, rebalances, _ = run_dual_momentum(close)
    first_execution = rebalances.index[0]
    first_decision = pd.Timestamp(rebalances.iloc[0].decision_session)
    assert first_execution > first_decision
    assert np.isclose(weights.loc[first_execution].sum(), 0.0)
    next_session = index[index.get_loc(first_execution) + 1]
    assert np.isclose(weights.loc[next_session].sum(), 1.0)
    assert daily.loc[first_execution, "transaction_cost"] > 0


def test_strategy_never_shorts_or_leverages_and_cost_stress_is_monotone():
    index = pd.bdate_range("2017-01-02", periods=420)
    rng = np.random.default_rng(17)
    close = pd.DataFrame(index=index)
    for symbol, drift in {"SPY": .0004, "QQQ": .0005, "GLD": .0002, "BIL": .00005}.items():
        close[symbol] = 100 * np.exp(np.cumsum(rng.normal(drift, .008, len(index))))
    base, weights, _, _ = run_dual_momentum(close, config=DualMomentumConfig(one_way_cost_bps=5))
    stress, _, _, _ = run_dual_momentum(
        close, config=DualMomentumConfig(one_way_cost_bps=20)
    )
    assert weights.ge(-1e-12).all().all()
    assert weights.sum(axis=1).le(1 + 1e-12).all()
    assert stress.net_return.sum() <= base.net_return.sum() + 1e-12
