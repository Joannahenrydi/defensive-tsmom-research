# Cross-Asset Dual Momentum v1 Report

## Decision

`HISTORICAL_CANDIDATE_PENDING_PROSPECTIVE`

The protocol was committed and frozen before this evaluation. The experiment contains one fixed
candidate, not a parameter search. All results are historical development evidence and
`orders_allowed` remains `false`.

## Method

The strategy ranks nine risk ETFs by equal-weight 63/126/252-session total-return momentum in
excess of BIL. At each month end it selects up to three strictly positive assets at one-third NAV
each and puts unused thirds in BIL. Decisions execute at the following session's close. The
backtest includes holding drift, adjusted distributions and one-way costs of 5, 10 and 20 bps.

## Matched historical results

| strategy              | period             | cagr   | excess_cagr   |   sharpe |   sortino | max_drawdown   |   annual_turnover |
|:----------------------|:-------------------|:-------|:--------------|---------:|----------:|:---------------|------------------:|
| dual_momentum_5bps    | historical_train   | 7.47%  | 7.30%         |    0.594 |     0.839 | -21.33%        |             5.702 |
| dual_momentum_5bps    | reused_development | 10.26% | 9.05%         |    0.82  |     1.106 | -17.28%        |             5.789 |
| dual_momentum_10bps   | historical_train   | 7.17%  | 6.99%         |    0.573 |     0.809 | -21.63%        |             5.702 |
| dual_momentum_10bps   | reused_development | 9.94%  | 8.73%         |    0.798 |     1.075 | -17.97%        |             5.789 |
| dual_momentum_20bps   | historical_train   | 6.56%  | 6.38%         |    0.531 |     0.748 | -22.21%        |             5.702 |
| dual_momentum_20bps   | reused_development | 9.31%  | 8.09%         |    0.752 |     1.011 | -19.35%        |             5.789 |
| SPY_buy_hold          | historical_train   | 7.07%  | 6.90%         |    0.427 |     0.605 | -51.87%        |             0     |
| SPY_buy_hold          | reused_development | 15.90% | 14.69%        |    0.837 |     1.146 | -33.72%        |             0     |
| BIL_buy_hold          | historical_train   | 0.17%  | 0.00%         |    0.281 |     0.401 | -0.78%         |             0     |
| BIL_buy_hold          | reused_development | 1.21%  | 0.00%         |    5.344 |    10.092 | -0.09%         |             0     |
| SPY_IEF_60_40         | historical_train   | 6.75%  | 6.58%         |    0.627 |     0.901 | -31.39%        |             0.277 |
| SPY_IEF_60_40         | reused_development | 12.20% | 10.99%        |    1.115 |     1.533 | -18.66%        |             0.264 |
| equal_weight_buy_hold | historical_train   | 3.72%  | 3.55%         |    0.393 |     0.556 | -31.45%        |             0     |
| equal_weight_buy_hold | reused_development | 13.44% | 12.23%        |    1.166 |     1.576 | -19.15%        |             0     |
| TSMOM_v33_T1_frozen   | historical_train   | 2.36%  | 2.19%         |    1.159 |     1.653 | -5.18%         |             0.406 |
| TSMOM_v33_T1_frozen   | reused_development | 5.31%  | 4.10%         |    1.076 |     1.469 | -7.33%         |             0.81  |

## Rolling 36-month diagnostics

| strategy              |   observations | positive_rate   | median   | worst   |
|:----------------------|---------------:|:----------------|:---------|:--------|
| BIL_buy_hold          |            252 | 100.00%         | 4.61%    | 4.18%   |
| SPY_IEF_60_40         |            252 | 100.00%         | 35.26%   | 11.55%  |
| SPY_buy_hold          |            252 | 100.00%         | 40.78%   | 1.12%   |
| TSMOM_v33_T1_frozen   |            252 | 100.00%         | 15.69%   | 9.89%   |
| dual_momentum_10bps   |            252 | 100.00%         | 15.51%   | 4.81%   |
| dual_momentum_20bps   |            252 | 100.00%         | 13.29%   | 2.91%   |
| dual_momentum_5bps    |            252 | 100.00%         | 16.69%   | 5.78%   |
| equal_weight_buy_hold |            252 | 100.00%         | 36.86%   | 11.65%  |

## Descriptive factor exposures

The regression uses net strategy return in excess of BIL against SPY, TLT, DBC and GLD returns in
excess of BIL. It is descriptive and does not establish causal alpha.

| strategy              | annualized_alpha   |   beta_spy |   beta_tlt |   beta_dbc |   beta_gld |   r_squared |
|:----------------------|:-------------------|-----------:|-----------:|-----------:|-----------:|------------:|
| dual_momentum_5bps    | -2.58%             |      0.438 |      0.31  |      0.033 |      0.202 |       0.504 |
| dual_momentum_10bps   | -2.86%             |      0.437 |      0.31  |      0.034 |      0.202 |       0.503 |
| dual_momentum_20bps   | -3.42%             |      0.437 |      0.31  |      0.034 |      0.201 |       0.502 |
| SPY_buy_hold          | 0.00%              |      1     |     -0     |     -0     |     -0     |       1     |
| BIL_buy_hold          | 0.00%              |      0     |      0     |      0     |      0     |     nan     |
| SPY_IEF_60_40         | 0.64%              |      0.571 |      0.142 |      0.005 |      0.007 |       0.992 |
| equal_weight_buy_hold | -0.19%             |      0.561 |      0.193 |      0.037 |      0.153 |       0.958 |
| TSMOM_v33_T1_frozen   | -0.35%             |      0.225 |      0.102 |      0.004 |      0.002 |       0.711 |

## Interpretation

The 5 bp candidate passed its frozen historical gate, but it did **not** dominate the simple
benchmarks. In reused development its CAGR/Sharpe were
10.26%/0.820,
versus 12.20%/1.115
for 60/40 and
13.44%/1.166
for equal-weight buy-and-hold. Its drawdown was lower than those two benchmarks, but far larger
than frozen TSMOM v33 T1. The candidate's reused-development factor-regression alpha was
-2.58%.
The evidence therefore supports retaining it as a simple directional allocation candidate, not
claiming a distinct market-neutral or factor-independent alpha.

## Frozen gate

- PASS — `train_positive_cagr_and_sharpe`
- PASS — `development_sharpe_above_0_50`
- PASS — `development_cagr_exceeds_bil`
- PASS — `development_drawdown_at_least_minus_20pct`
- PASS — `development_20bps_cagr_positive`
- PASS — `development_rolling_36m_positive_rate_at_least_60pct`
- PASS — `accounting_constraints`


Passing this historical gate would only retain the candidate for a future prospective record. It
would not demonstrate future profitability or authorize paper/live orders. Factor exposures,
yearly returns and rolling 36-month returns are provided as diagnostics in the adjacent CSV files.
