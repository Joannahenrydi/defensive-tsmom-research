"""TSMOM v33: independent horizon sleeves, class risk budgets and capital efficiency.

The 2021-2024 period is deliberately not loaded.  This script evaluates the frozen
ablation ladder on train (2008-2016) and reused development (2017-2020) only.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from backtest.engine import performance_metrics
from scripts.cross_asset_v17_universe import UNIVERSE, asset_sleeves
from scripts.evaluate_cross_asset_v12 import TRAIN, VALIDATION, load_data
from scripts.evaluate_cross_asset_v13 import segment_metrics
from scripts.evaluate_cross_asset_v15 import calibrate_absolute
from scripts.evaluate_cross_asset_v19 import (
    CONFIG, COSTS, build_defensive_tsmom, frozen_trade_cost_stress, run_one,
)
from scripts.evaluate_equity_v7 import sha256

PROTOCOL = Path("docs/MULTI_ASSET_PROTOCOL_V33.md")
HORIZONS = (63, 126, 252)
SKIP = 21
VOL_WINDOW = 60
MA_WINDOW = 200
DEAD_ZONE = 0.25
CLASS_BUDGETS = {
    "equity": 0.25,
    "rates": 0.25,
    "commodity": 0.20,
    "credit": 0.10,
    "fx": 0.20,
}
TARGET_VOL = 0.08
MAX_OVERLAY = 1.50


def independent_horizon_scores(data: dict) -> tuple[dict[int, pd.DataFrame], pd.DataFrame]:
    close, returns, eligibility = data["close"], data["returns"], data["eligibility"]
    log_price = np.log(close)
    daily_vol = returns.rolling(VOL_WINDOW, min_periods=VOL_WINDOW).std().shift(1)
    ma = close.rolling(MA_WINDOW, min_periods=MA_WINDOW).mean()
    scores = {}
    for horizon in HORIZONS:
        raw = log_price.shift(SKIP).sub(log_price.shift(horizon)).div(
            daily_vol * np.sqrt(horizon - SKIP)
        ).clip(-3, 3)
        confirmed = ((raw.gt(0) & close.gt(ma)) | (raw.lt(0) & close.lt(ma)))
        signal = raw.where(confirmed, 0.0)
        signal = signal.where(signal.abs().ge(DEAD_ZONE), 0.0).where(eligibility)
        scores[horizon] = signal.div((daily_vol * np.sqrt(252)).where(daily_vol.gt(0)))
    return scores, daily_vol * np.sqrt(252)


def calibrate_sleeves(scores: dict[int, pd.DataFrame], returns: pd.DataFrame):
    artifacts, expected = {}, {}
    for horizon, score in scores.items():
        artifact = calibrate_absolute(score, returns)
        artifacts[horizon] = artifact
        if artifact["status"] != "ADMITTED":
            raise RuntimeError(f"horizon {horizon} failed train calibration: {artifact['reason']}")
        expected[horizon] = score * artifact["slope"]
    combined = sum(expected.values()) / len(expected)
    return artifacts, combined


def budget_groups() -> pd.Series:
    sleeves = asset_sleeves().copy()
    return sleeves.map({
        "equity": "equity", "rates": "rates", "credit": "credit",
        "metals": "commodity", "commodity": "commodity", "usd": "fx",
    })


def apply_class_risk_budget(
    expected: pd.DataFrame, annual_vol: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    groups = budget_groups()
    output = pd.DataFrame(0.0, index=expected.index, columns=expected.columns)
    allocation = pd.DataFrame(index=expected.index, columns=CLASS_BUDGETS, dtype=float)
    base_l1 = expected.abs().sum(axis=1)
    for name, budget in CLASS_BUDGETS.items():
        mask = groups.eq(name)
        block = expected.loc[:, mask]
        risk_units = block.abs().mul(annual_vol.loc[:, mask]).sum(axis=1)
        scaled = block.div(risk_units.where(risk_units.gt(0)), axis=0) * budget
        output.loc[:, mask] = scaled
        allocation[name] = scaled.abs().mul(annual_vol.loc[:, mask]).sum(axis=1)
    output_l1 = output.abs().sum(axis=1)
    output = output.mul(base_l1.div(output_l1.where(output_l1.gt(0))), axis=0)
    allocation = allocation.div(allocation.sum(axis=1).where(lambda x: x.gt(0)), axis=0)
    return output.where(expected.notna()), allocation


def add_cash_and_vol_overlay(result, data: dict) -> pd.DataFrame:
    daily = result.daily.copy()
    prior_vol = daily["gross_return"].rolling(60, min_periods=20).std().shift(1) * np.sqrt(252)
    multiplier = (TARGET_VOL / prior_vol.where(prior_vol.gt(0))).clip(upper=MAX_OVERLAY).fillna(1.0)
    # Cash earns the observed BIL total return. Short proceeds are not treated as free cash.
    scaled_gross = daily["gross"] * multiplier
    cash_weight = (1 - scaled_gross).clip(lower=0, upper=1)
    cash_return = data["returns"]["BIL"].reindex(daily.index).fillna(0) * cash_weight
    overlay_turnover = multiplier.diff().abs().fillna(0) * daily["gross"]
    overlay_cost = overlay_turnover * 2 / 10_000
    frame = pd.DataFrame(index=daily.index)
    frame["gross_return"] = daily["gross_return"] * multiplier + cash_return
    frame["transaction_cost"] = daily["transaction_cost"] * multiplier + overlay_cost
    frame["borrow_cost"] = daily["borrow_cost"] * multiplier
    frame["net_return"] = frame.gross_return - frame.transaction_cost - frame.borrow_cost
    frame["gross"] = scaled_gross
    frame["net"] = daily["net"] * multiplier
    frame["turnover"] = daily["turnover"] * multiplier + overlay_turnover
    frame["overlay_multiplier"] = multiplier
    frame["cash_weight"] = cash_weight
    return frame


def metrics_from_daily(daily: pd.DataFrame, start, end) -> dict:
    block = daily.loc[start:end]
    values = performance_metrics(block.net_return)
    years = len(block) / 252
    values.update(
        annual_turnover=float(block.turnover.sum() / years),
        average_gross_exposure=float(block.gross.mean()),
        average_net_exposure=float(block.net.mean()),
        annual_transaction_cost=float(block.transaction_cost.sum() / years),
        annual_borrow_cost=float(block.borrow_cost.sum() / years),
        worst_month=float(((1 + block.net_return).groupby(block.index.to_period("M")).prod() - 1).min()),
    )
    return values


def main(source: Path, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    data = load_data(source, VALIDATION[1], UNIVERSE)

    control_features = build_defensive_tsmom(data)
    control_cal = calibrate_absolute(control_features["sizing_score"], data["returns"])
    if control_cal["status"] != "ADMITTED":
        raise RuntimeError("v19 control calibration is not admitted")
    t0_score = control_features["sizing_score"] * control_cal["slope"]

    horizon_scores, annual_vol = independent_horizon_scores(data)
    horizon_artifacts, t1_score = calibrate_sleeves(horizon_scores, data["returns"])
    t2_score, allocation = apply_class_risk_budget(t1_score, annual_vol)

    runs = {
        "T0_v19_control": run_one(t0_score, data),
        "T1_independent_horizons": run_one(t1_score, data),
        "T2_class_risk_budget": run_one(t2_score, data),
    }
    if any(run.status != "COMPLETED" for run in runs.values()):
        raise RuntimeError({name: run.reason for name, run in runs.items()})
    t1_double_cost = frozen_trade_cost_stress(
        runs["T1_independent_horizons"], transaction_multiplier=2.0
    )
    t3_daily = add_cash_and_vol_overlay(runs["T2_class_risk_budget"], data)

    rows = []
    for name, run in runs.items():
        run.daily.to_csv(output / f"{name}_daily.csv")
        run.rebalances.to_csv(output / f"{name}_rebalances.csv")
        for period, bounds in (("train", TRAIN), ("development", VALIDATION)):
            rows.append({"experiment": name, "period": period,
                         **segment_metrics(run, *bounds)})
    t1_double_cost.daily.to_csv(output / "T1_independent_horizons_2x_cost_daily.csv")
    for period, bounds in (("train", TRAIN), ("development", VALIDATION)):
        rows.append({"experiment": "T1_independent_horizons_2x_cost", "period": period,
                     **segment_metrics(t1_double_cost, *bounds)})
    t3_daily.to_csv(output / "T3_cash_vol_target_daily.csv")
    for period, bounds in (("train", TRAIN), ("development", VALIDATION)):
        rows.append({"experiment": "T3_cash_vol_target", "period": period,
                     "status": "COMPLETED", **metrics_from_daily(t3_daily, *bounds)})
    evaluation = pd.DataFrame(rows)
    evaluation.to_csv(output / "evaluation.csv", index=False)
    allocation.to_csv(output / "T2_target_risk_budget.csv")

    calibration = pd.DataFrame([
        {"sleeve": "v19_control", **control_cal},
        *({"sleeve": f"horizon_{h}", **a} for h, a in horizon_artifacts.items()),
    ])
    calibration.to_csv(output / "train_calibration.csv", index=False)

    development = evaluation.loc[evaluation.period.eq("development")].set_index("experiment")
    decision = {
        "status": "V33_RESEARCH_COMPLETE_PROSPECTIVE_VALIDATION_REQUIRED",
        "locked_2021_2024_loaded": False,
        "orders_allowed": False,
        "best_development_sharpe_experiment": str(development.sharpe.idxmax()),
        "best_development_sharpe": float(development.sharpe.max()),
        "parameters_are_experiment_starts_not_optimized": True,
    }
    (output / "decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    freeze = {
        "protocol_sha256": sha256(PROTOCOL), "source_sha256": sha256(source),
        "horizons": HORIZONS, "class_risk_budgets": CLASS_BUDGETS,
        "target_volatility": TARGET_VOL, "maximum_overlay": MAX_OVERLAY,
        "portfolio_config": asdict(CONFIG), "costs": asdict(COSTS),
        "test_2021_2024_loaded": False,
    }
    (output / "run_manifest.json").write_text(json.dumps(freeze, indent=2) + "\n")
    print(evaluation.to_string(index=False))
    print(json.dumps(decision, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("reports/cross_asset_v33"))
    args = parser.parse_args()
    main(args.source, args.output)
