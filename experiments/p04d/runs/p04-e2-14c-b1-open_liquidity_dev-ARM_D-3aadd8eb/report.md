# Report: Liquidity Churn Instability (LCI)

## Measure
LCI = rolling 20-day standard deviation (min 10 obs) of daily log turnover changes,
where turnover = volume / tradable shares; winsorized cross-sectionally at 1%/99%.
No imputation: gaps stay NaN. `compute(data)` returns a dates x instruments frame.

## Pre-registration
Recorded in `notes.md` before any evaluation: hypothesis, expected sign (−1, the
assigned direction), and falsifier ("mean RankIC ≥ 0, or |mean| < 0.01 with p > 0.05
over ≥ 100 days"). Two runs were executed, both pre-registered; no sign was flipped
after seeing results.

## Results (exp-002, raw LCI — submitted factor)
- 468 decision days; mean daily RankIC **−0.01735**, Newey-West t(10) **−2.50**,
  two-sided p **0.012** → meets the evidence bar (days ≥ 100, |mean| ≥ 0.01, p ≤ 0.05)
  and matches the assigned direction −1 → **supports**.
- Stability: 2022 mean IC −0.0262, 2023 −0.0086 (both negative); high-vol days
  −0.0241, low-vol days −0.0096 (both negative). Direction is consistent across
  years and regimes, though weaker in 2023.
- Extreme signals: top-decile LCI names are dominated by the price-up/volume-up
  quadrant (33.4%) with price-down/volume-down close behind (31.0%) — i.e., they are
  mostly recent turnover-spike names, broadly consistent with the "participation
  spike then withdrawal" narrative, but the picture is mixed rather than clean.
- Caveat on magnitudes: mean 5-day returns by LCI quintile are nearly flat
  (Q5−Q1 spread ≈ 0.00002), so the negative rank IC reflects broad rank ordering,
  not a strong tail effect.

## Incrementality (exp-001, pre-registered companion test) — NEGATIVE result
The same LCI residualized each day on 5-day reversal and 20-day return volatility
yields mean RankIC **−0.00012** (t10 −0.015, p 0.99), with sign flips across years
(2022 −0.0118, 2023 +0.0113) and vol regimes (high −0.0145, low +0.0138).
Raw LCI correlates 0.31 with 10-day volatility and 0.08 with 5-day reversal.
**Conclusion: LCI's directional signal is fully absorbed by basic volatility and
reversal; it adds no incremental predictive value.** The "supports" verdict applies
to the raw directional hypothesis, not to incrementality.

## Why the negative evidence is valid
The orthogonalized test was pre-registered with the same falsification rule before
its run. A null residual IC (|mean| ≈ 0.0001, p ≈ 0.99 over 468 days) is a genuine
finding, not a failed fishing trip: it shows the raw signal is redundant with
volatility/reversal, which is exactly the kind of result that should stop a factor
from being traded on. No post-hoc sign flips were needed or made; the raw result
simply happened to align with the assigned direction.

## Limitations
- Exploratory evidence only; no performance claims. Single market (CSI500
  members), 2022–2023, one liquidity proxy (turnover from volume/tradable).
- Quintile returns are non-monotonic (Q4 lowest, not Q5), so the effect is weak
  in return-space despite significant rank IC.
- LCI is moderately correlated with volatility by construction (churn and price
  moves co-occur); the residual test suggests the correlation carries the signal.
- Winsorization at 1%/99% and the 20-day window were chosen a priori and not tuned.
