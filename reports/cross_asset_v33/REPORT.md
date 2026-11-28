# TSMOM v33 — Multi-Sleeve Architecture Study

## Decision

`T1_INDEPENDENT_HORIZONS_RESEARCH_WINNER — PROSPECTIVE_VALIDATION_REQUIRED`

The 2021–2024 period was not loaded. Results use train 2008–2016 and the already reused
development period 2017–2020. No result authorizes orders.

## Ablation results

| Experiment | Train CAGR | Train Sharpe | Development CAGR | Development Sharpe | Development Max DD |
|---|---:|---:|---:|---:|---:|
| T0 v19 control | 2.45% | 1.210 | 3.60% | 0.927 | -9.53% |
| **T1 independent horizons** | **2.36%** | **1.159** | **5.31%** | **1.076** | **-7.33%** |
| T1, 2× transaction cost | 2.35% | 1.154 | 5.29% | 1.073 | -7.33% |
| T2 class risk budget | 0.80% | 0.480 | 1.68% | 0.843 | -4.35% |
| T3 cash + vol target | 1.33% | 0.526 | 2.54% | 0.861 | -6.47% |

## Findings

Treating 63/126/252-session trends as separately calibrated, equally weighted alpha sleeves
improved development CAGR by 1.71 percentage points and Sharpe by 0.149 while reducing drawdown.
The result survived doubled transaction costs.

The prespecified class risk budget reduced drawdown but also removed too much expected return.
Adding cash yield and an 8% volatility overlay recovered part of that loss, but did not beat T1.
This shows that capital scaling can amplify a weak allocation but cannot repair the alpha removed
by an unsuitable budget.

The clean next step is to freeze T1 without selecting new weights and evaluate it prospectively.
T2 and T3 are rejected as replacements in this study. The 2021–2024 data remain excluded because
they have already influenced the research agenda.
