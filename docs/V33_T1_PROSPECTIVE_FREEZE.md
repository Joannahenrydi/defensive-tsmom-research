# v33 T1 Prospective Freeze

T1 is frozen as the current TSMOM research candidate. This freeze does not claim future
profitability and does not authorize paper or live orders.

## Frozen signal

- Three independent absolute-trend sleeves: 63, 126 and 252 sessions.
- Each sleeve skips the most recent 21 sessions, uses lagged 60-session volatility, the frozen
  200-session directional confirmation and 0.25 dead zone.
- Each sleeve receives its own positive train-only zero-intercept calibration.
- The three calibrated expected-return panels are combined 1/3, 1/3, 1/3.
- No historical-Sharpe weighting, asset-class risk budget, dynamic regime filter, cash overlay or
  leverage overlay is permitted.

## Frozen portfolio and costs

The v19 portfolio remains unchanged: 10-session rebalance, 8% annual volatility cap, 100% gross,
10% name, 60% net, 25% turnover, 0.10% ADV participation, factor/sleeve caps, 1 bp half-spread,
1 bp slippage, square-root impact 0.10 and 1% annual short borrow.

## Evidence boundary

- Train: 2008–2016.
- Reused development: 2017–2020.
- 2021–2024 is already contaminated by earlier project research and is not a new OOS sample.
- The next admissible evidence must be a prospectively timestamped dataset not used to design T1.
- Failure may not be repaired by changing T1 and rescoring the same prospective window.

The frozen decision is `T1_FROZEN_PENDING_PROSPECTIVE_EVIDENCE`; `orders_allowed=false`.
