# v33 — Multi-Sleeve TSMOM Architecture Study

This protocol evaluates a fixed ablation ladder after v19 OOS decay was observed. The 2021–2024
period is contaminated by prior inspection and is not loaded. Results cover train 2008–2016 and
reused development 2017–2020 only. A future prospective sample is required.

## Fixed ladder

- `T0`: frozen v19 control.
- `T1`: 63/126/252-session trends calibrated independently on train and combined equally. No
  historical-Sharpe weighting is allowed.
- `T2`: T1 with signal-risk allocation targets of equity 25%, rates 25%, commodity/metals 20%,
  credit 10% and FX 20%. These are ex-ante signal-risk budgets, not nominal capital weights.
- `T3`: T2 plus observed BIL return on uninvested cash and one causal 8% volatility overlay capped
  at 1.5x. Overlay turnover pays an additional 2 bp. Short proceeds are not treated as free cash.

Portfolio constraints, costs, point-in-time eligibility and next-session accounting remain those
of v19. Parameters are research starting points and may not be tuned to 2021–2024.

## Interpretation

The experiment is diagnostic. No candidate is admitted by target Sharpe/CAGR alone. Each ablation
must show whether improvement comes from alpha decomposition, class allocation or capital use.
`orders_allowed` remains false.
