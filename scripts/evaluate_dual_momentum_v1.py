"""Evaluate the frozen cross-asset dual-momentum v1 candidate once."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd

from backtest.dual_momentum import (
    DualMomentumConfig,
    run_dual_momentum,
    run_static_allocation,
)
from backtest.engine import performance_metrics
from scripts.evaluate_cross_asset_v12 import TRAIN, VALIDATION, load_data

PROTOCOL = Path("docs/DUAL_MOMENTUM_V1_PROTOCOL.md")
UNIVERSE = ["SPY", "QQQ", "EFA", "EEM", "GLD", "DBC", "IEF", "TLT", "VNQ", "BIL"]
BASELINE_COST_BPS = 5.0
ROLLING_SESSIONS = 756
FREEZE_REF = "dual-momentum-v1-protocol-freeze"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sortino_ratio(returns: pd.Series) -> float:
    usable = returns.dropna()
    downside = usable.clip(upper=0)
    deviation = float(np.sqrt((downside.pow(2)).mean()) * np.sqrt(252))
    return float(usable.mean() * 252 / deviation) if deviation > 0 else np.nan


def metrics(returns: pd.Series, turnover: pd.Series, bil: pd.Series) -> dict:
    result = performance_metrics(returns)
    bil_metrics = performance_metrics(bil.reindex(returns.index).dropna())
    years = len(returns.dropna()) / 252
    result.update(
        sortino=sortino_ratio(returns),
        excess_cagr=float(result["cagr"] - bil_metrics["cagr"]),
        annual_turnover=float(turnover.reindex(returns.index).fillna(0).sum() / years),
        bil_cagr=float(bil_metrics["cagr"]),
    )
    return result


def rolling_returns(series: pd.Series, window: int = ROLLING_SESSIONS) -> pd.Series:
    return series.rolling(window, min_periods=window).apply(np.prod, raw=True).sub(1)


def factor_exposure(strategy: pd.Series, asset_returns: pd.DataFrame) -> dict:
    bil = asset_returns["BIL"]
    y = strategy.sub(bil)
    factor_names = ["SPY", "TLT", "DBC", "GLD"]
    factors = asset_returns[factor_names].sub(bil, axis=0)
    joined = pd.concat([y.rename("strategy"), factors], axis=1).dropna()
    if len(joined) < 60:
        return {"observations": len(joined)}
    matrix = np.column_stack([np.ones(len(joined)), joined[factor_names].to_numpy()])
    coefficients = np.linalg.lstsq(matrix, joined.strategy.to_numpy(), rcond=None)[0]
    fitted = matrix @ coefficients
    residual = joined.strategy.to_numpy() - fitted
    total = float(np.square(joined.strategy.to_numpy() - joined.strategy.mean()).sum())
    result = {
        "observations": len(joined),
        "annualized_alpha": float(coefficients[0] * 252),
        "r_squared": float(1 - np.square(residual).sum() / total) if total > 0 else np.nan,
    }
    result.update({f"beta_{name.lower()}": float(value)
                   for name, value in zip(factor_names, coefficients[1:])})
    return result


def static_benchmarks(close: pd.DataFrame) -> dict[str, pd.DataFrame]:
    targets = {
        "SPY_buy_hold": (pd.Series({"SPY": 1.0}), False),
        "BIL_buy_hold": (pd.Series({"BIL": 1.0}), False),
        "SPY_IEF_60_40": (pd.Series({"SPY": 0.6, "IEF": 0.4}), True),
        "equal_weight_buy_hold": (pd.Series(0.1, index=UNIVERSE), False),
    }
    runs = {}
    for name, (target, monthly) in targets.items():
        daily, _ = run_static_allocation(
            close, target, one_way_cost_bps=BASELINE_COST_BPS, monthly_rebalance=monthly
        )
        runs[name] = daily
    return runs


def write_report(
    output: Path,
    comparison: pd.DataFrame,
    rolling_summary: pd.DataFrame,
    factor_table: pd.DataFrame,
    decision: dict,
) -> None:
    display = comparison.loc[:, [
        "strategy", "period", "cagr", "excess_cagr", "sharpe", "sortino",
        "max_drawdown", "annual_turnover",
    ]].copy()
    for column in ("cagr", "excess_cagr", "max_drawdown"):
        display[column] = display[column].map(lambda value: f"{value:.2%}")
    for column in ("sharpe", "sortino", "annual_turnover"):
        display[column] = display[column].map(lambda value: f"{value:.3f}")
    rolling_display = rolling_summary.loc[
        rolling_summary.period.eq("reused_development"),
        ["strategy", "observations", "positive_rate", "median", "worst"],
    ].copy()
    for column in ("positive_rate", "median", "worst"):
        rolling_display[column] = rolling_display[column].map(lambda value: f"{value:.2%}")
    factor_display = factor_table.loc[
        factor_table.period.eq("reused_development"),
        ["strategy", "annualized_alpha", "beta_spy", "beta_tlt", "beta_dbc", "beta_gld",
         "r_squared"],
    ].copy()
    factor_display["annualized_alpha"] = factor_display["annualized_alpha"].map(
        lambda value: f"{value:.2%}"
    )
    for column in ("beta_spy", "beta_tlt", "beta_dbc", "beta_gld", "r_squared"):
        factor_display[column] = factor_display[column].map(lambda value: f"{value:.3f}")
    development = comparison.loc[comparison.period.eq("reused_development")].set_index("strategy")
    report = f"""# Cross-Asset Dual Momentum v1 Report

## Decision

`{decision['status']}`

The protocol was committed and frozen before this evaluation. The experiment contains one fixed
candidate, not a parameter search. All results are historical development evidence and
`orders_allowed` remains `false`.

## Method

The strategy ranks nine risk ETFs by equal-weight 63/126/252-session total-return momentum in
excess of BIL. At each month end it selects up to three strictly positive assets at one-third NAV
each and puts unused thirds in BIL. Decisions execute at the following session's close. The
backtest includes holding drift, adjusted distributions and one-way costs of 5, 10 and 20 bps.

## Matched historical results

{display.to_markdown(index=False)}

## Rolling 36-month diagnostics

{rolling_display.to_markdown(index=False)}

## Descriptive factor exposures

The regression uses net strategy return in excess of BIL against SPY, TLT, DBC and GLD returns in
excess of BIL. It is descriptive and does not establish causal alpha.

{factor_display.to_markdown(index=False)}

## Interpretation

The 5 bp candidate passed its frozen historical gate, but it did **not** dominate the simple
benchmarks. In reused development its CAGR/Sharpe were
{development.loc['dual_momentum_5bps', 'cagr']:.2%}/{development.loc['dual_momentum_5bps', 'sharpe']:.3f},
versus {development.loc['SPY_IEF_60_40', 'cagr']:.2%}/{development.loc['SPY_IEF_60_40', 'sharpe']:.3f}
for 60/40 and
{development.loc['equal_weight_buy_hold', 'cagr']:.2%}/{development.loc['equal_weight_buy_hold', 'sharpe']:.3f}
for equal-weight buy-and-hold. Its drawdown was lower than those two benchmarks, but far larger
than frozen TSMOM v33 T1. The candidate's reused-development factor-regression alpha was
{factor_table.loc[(factor_table.strategy.eq('dual_momentum_5bps')) & factor_table.period.eq('reused_development'), 'annualized_alpha'].iloc[0]:.2%}.
The evidence therefore supports retaining it as a simple directional allocation candidate, not
claiming a distinct market-neutral or factor-independent alpha.

## Frozen gate

"""
    for name, passed in decision["gates"].items():
        report += f"- {'PASS' if passed else 'FAIL'} — `{name}`\n"
    report += """

Passing this historical gate would only retain the candidate for a future prospective record. It
would not demonstrate future profitability or authorize paper/live orders. Factor exposures,
yearly returns and rolling 36-month returns are provided as diagnostics in the adjacent CSV files.
"""
    (output / "REPORT.md").write_text(report)


def main(source: Path, output: Path, tsmom_benchmark: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    data = load_data(source, VALIDATION[1], universe=UNIVERSE)
    close = data["close"]
    asset_returns = data["returns"]
    config = DualMomentumConfig(one_way_cost_bps=BASELINE_COST_BPS)

    candidate_runs: dict[str, pd.DataFrame] = {}
    baseline_weights = baseline_rebalances = baseline_scores = None
    for cost in (5.0, 10.0, 20.0):
        daily, weights, rebalances, scores = run_dual_momentum(
            close, config=replace(config, one_way_cost_bps=cost)
        )
        name = f"dual_momentum_{int(cost)}bps"
        candidate_runs[name] = daily
        daily.to_csv(output / f"{name}_daily.csv")
        if cost == BASELINE_COST_BPS:
            baseline_weights, baseline_rebalances, baseline_scores = weights, rebalances, scores
    baseline_weights.to_csv(output / "dual_momentum_5bps_weights.csv")
    baseline_rebalances.to_csv(output / "dual_momentum_5bps_rebalances.csv")
    baseline_scores.to_csv(output / "dual_momentum_scores.csv")

    runs = {**candidate_runs, **static_benchmarks(close)}
    tsmom = pd.read_csv(tsmom_benchmark, parse_dates=["session"]).set_index("session")
    runs["TSMOM_v33_T1_frozen"] = tsmom

    rows, rolling_rows, factor_rows, yearly_rows = [], [], [], []
    periods = {"historical_train": TRAIN, "reused_development": VALIDATION}
    bil_return = asset_returns["BIL"].fillna(0)
    for strategy, daily in runs.items():
        for period, (start, end) in periods.items():
            subset = daily.loc[start:end]
            if subset.empty:
                continue
            row = {"strategy": strategy, "period": period}
            row.update(metrics(subset.net_return, subset.get("turnover", pd.Series(0.0)),
                               bil_return.loc[start:end]))
            rows.append(row)
            rolling = rolling_returns(1 + subset.net_return)
            for session, value in rolling.dropna().items():
                rolling_rows.append({"strategy": strategy, "period": period,
                                     "session": session, "rolling_36m_return": value})
            exposure = factor_exposure(subset.net_return, asset_returns.loc[start:end])
            factor_rows.append({"strategy": strategy, "period": period, **exposure})
            yearly = (1 + subset.net_return).groupby(subset.index.year).prod().sub(1)
            for year, value in yearly.items():
                yearly_rows.append({"strategy": strategy, "period": period,
                                    "year": int(year), "net_return": float(value)})

    comparison = pd.DataFrame(rows)
    rolling_table = pd.DataFrame(rolling_rows)
    factor_table = pd.DataFrame(factor_rows)
    yearly_table = pd.DataFrame(yearly_rows)
    comparison.to_csv(output / "comparison.csv", index=False)
    rolling_table.to_csv(output / "rolling_36m_returns.csv", index=False)
    factor_table.to_csv(output / "factor_exposures.csv", index=False)
    yearly_table.to_csv(output / "yearly_returns.csv", index=False)
    rolling_summary = (
        rolling_table.groupby(["strategy", "period"]).rolling_36m_return
        .agg(
            observations="count",
            positive_rate=lambda values: values.gt(0).mean(),
            median="median",
            worst="min",
            best="max",
        )
        .reset_index()
    )
    rolling_summary.to_csv(output / "rolling_36m_summary.csv", index=False)

    def select(strategy: str, period: str) -> pd.Series:
        return comparison.loc[
            comparison.strategy.eq(strategy) & comparison.period.eq(period)
        ].iloc[0]

    train = select("dual_momentum_5bps", "historical_train")
    development = select("dual_momentum_5bps", "reused_development")
    development_20 = select("dual_momentum_20bps", "reused_development")
    bil = select("BIL_buy_hold", "reused_development")
    development_rolling = rolling_table.loc[
        rolling_table.strategy.eq("dual_momentum_5bps")
        & rolling_table.period.eq("reused_development"), "rolling_36m_return"
    ]
    accounting_ok = bool(
        baseline_weights.ge(-1e-10).all().all()
        and baseline_weights.abs().sum(axis=1).le(1 + 1e-10).all()
        and baseline_rebalances.gross_target.le(1 + 1e-10).all()
    )
    gates = {
        "train_positive_cagr_and_sharpe": bool(train.cagr > 0 and train.sharpe > 0),
        "development_sharpe_above_0_50": bool(development.sharpe > 0.50),
        "development_cagr_exceeds_bil": bool(development.cagr > bil.cagr),
        "development_drawdown_at_least_minus_20pct": bool(development.max_drawdown >= -0.20),
        "development_20bps_cagr_positive": bool(development_20.cagr > 0),
        "development_rolling_36m_positive_rate_at_least_60pct": bool(
            not development_rolling.empty and development_rolling.gt(0).mean() >= 0.60
        ),
        "accounting_constraints": accounting_ok,
    }
    passed = all(gates.values())
    decision = {
        "status": (
            "HISTORICAL_CANDIDATE_PENDING_PROSPECTIVE"
            if passed else "DUAL_MOMENTUM_V1_REJECTED"
        ),
        "gates": gates,
        "orders_allowed": False,
        "independent_oos_claim": False,
        "historical_periods_are_development_evidence": True,
        "freeze_ref": FREEZE_REF,
    }
    (output / "decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    manifest = {
        "protocol_sha256": sha256(PROTOCOL),
        "source_sha256": sha256(source),
        "tsmom_v33_t1_sha256": sha256(tsmom_benchmark),
        "config": asdict(config),
        "universe": UNIVERSE,
        "matched_windows": {name: [str(start.date()), str(end.date())]
                            for name, (start, end) in periods.items()},
        "cost_stresses_bps_one_way": [5, 10, 20],
        "orders_allowed": False,
    }
    (output / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    write_report(output, comparison, rolling_summary, factor_table, decision)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source", type=Path,
        default=Path("output/cross_asset_etfs_v17/etf_daily.csv"),
    )
    parser.add_argument(
        "--output", type=Path, default=Path("reports/dual_momentum_v1")
    )
    parser.add_argument("--tsmom-benchmark", type=Path, required=True)
    arguments = parser.parse_args()
    main(arguments.source, arguments.output, arguments.tsmom_benchmark)
