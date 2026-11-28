# Dual Momentum v1 — Frozen Research Protocol

Frozen on 2026-11-28 before evaluating the dual-momentum candidate. This protocol defines one
candidate and contains no parameter search. All historical periods in this repository have been
examined by earlier research and are development evidence, not independent out-of-sample proof.

## Research data and matched windows

- Source: the existing third-party adjusted 45-ETF v17 snapshot; no new download or retrospective
  universe substitution is permitted.
- Historical train diagnostic: 2008-01-02 through 2016-12-30.
- Reused development diagnostic: 2017-01-03 through 2020-12-31.
- Comparisons use identical sessions within each window. The frozen TSMOM v33 T1 daily artifact is
  read only as a benchmark and must be hash-recorded.
- The already inspected 2021–2024 interval is not used by this experiment. A future prospective
  record is required for independent evidence.

## Frozen strategy

The investable set is `SPY, QQQ, EFA, EEM, GLD, DBC, IEF, TLT, VNQ, BIL`. Adjusted close is used
as the total-return series. On each month's final observed session, compute for every non-BIL ETF:

```text
score = mean((63-session return - BIL 63-session return),
             (126-session return - BIL 126-session return),
             (252-session return - BIL 252-session return))
```

Rank deterministically by descending score and then symbol. Select at most the top three ETFs with
a strictly positive score. Each selected ETF receives exactly one third of NAV. Allocate all
remaining capital to BIL. BIL cannot be selected as a risk asset. No short position, leverage,
volatility scaling, risk-parity overlay, signal skip, moving-average filter or parameter fitting is
allowed.

The decision uses the completed decision close. The resulting order executes at the next session's
close and only earns returns after that execution. Holdings drift between executions. Adjusted
prices include distributions. One-way transaction cost equals turnover times 5 bps in the baseline;
otherwise identical 10 and 20 bp runs are mandatory. Initial deployment and later reallocations
are charged. No forced liquidation is assumed at an arbitrary reporting-window boundary.

## Frozen benchmarks

- SPY buy-and-hold, with one initial deployment.
- BIL buy-and-hold, with one initial deployment.
- 60/40 SPY/IEF, rebalanced monthly with the same next-session-close convention.
- Equal-weight buy-and-hold of all ten ETFs, with one initial deployment.
- Frozen TSMOM v33 T1 from its committed daily result artifact.

The first four benchmarks use 5 bps one-way cost and the same adjusted history. Factor diagnostics
regress each net strategy return in excess of BIL on contemporaneous SPY, TLT, DBC and GLD returns
in excess of BIL, with an intercept. They are descriptive, not selection inputs.

## Prespecified historical evidence gate

The candidate is labeled `HISTORICAL_CANDIDATE_PENDING_PROSPECTIVE` only if every condition holds:

1. Train net CAGR and Sharpe at 5 bps are positive.
2. Reused-development net Sharpe at 5 bps exceeds 0.50.
3. Reused-development net CAGR at 5 bps exceeds the matched BIL CAGR.
4. Reused-development maximum drawdown is no worse than -20%.
5. Reused-development net CAGR remains positive at 20 bps one-way cost.
6. At least 60% of available rolling 756-session returns are positive in development.
7. Accounting checks show no negative weights, gross exposure above 100%, or failed executions.

Failure is reported without changing the rules or thresholds. Passing is not live approval. Every
artifact must retain `orders_allowed=false`; future independent prospective validation is required.

