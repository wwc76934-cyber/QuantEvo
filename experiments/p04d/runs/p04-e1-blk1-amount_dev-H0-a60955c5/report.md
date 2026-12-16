# Report: Traded-Value Ratio Factor (amount / trailing 12-session mean amount)

## Factor definition

`ratio_t = amount_t / mean(amount_{t-11}, ..., amount_t)`

- Trailing 12-session arithmetic mean **including today**.
- `rolling(12, min_periods=12)` on the raw `amount` frame: any NaN inside the
  window (inactive/suspended observation) leaves the mean NaN, so the ratio is
  NaN. A full 12-session window of valid observations is therefore required;
  no imputation, no forward filling.
- Output is a float DataFrame with exactly the same axes as the input wide
  frames (dates x instruments), NaN for gaps. No file access inside `compute`.

## Hypothesis (assigned direction: +1)

High traded value relative to its own recent norm (a dollar-volume spike)
predicts **higher** future 5-day returns, evaluated with
`open(t+6)/open(t+1)-1` and paired daily cross-sectional ranks (RankIC).

## Results (CSI500 member-only panel, 2022–2023, 1 trial)

| Statistic | Value | Threshold for directional evidence |
|---|---|---|
| Days with valid IC | 467 | ≥ 100 ✓ |
| Mean daily RankIC | **-0.00661** | \|mean\| ≥ 0.01 ✗ |
| Newey-West t (lag 10) | **-0.7984** | — |
| Two-sided p | **0.425** | ≤ 0.05 ✗ |
| Annual mean IC | 2022: -0.0084, 2023: -0.0049 | both years negative |

Diagnostics: post-65d tradable coverage 0.988; NaN rate 3.57%; quintile
5-day returns essentially flat (Q5–Q1 spread ≈ +1e-05); high-vol days mean IC
-0.0092 vs low-vol days -0.0052 (both negative, no regime where the +1
hypothesis works). Baseline rank correlation with the trailing-mean-amount
baseline is 1.0, so the factor's cross-sectional ordering is dominated by the
level of traded value; correlation with 5-day momentum (ret5) is 0.36.

## Verdict: **insufficient**

The pre-registered rule requires 100+ days, |mean RankIC| ≥ 0.01 and
two-sided p ≤ 0.05 for directional evidence. Days criterion is met, but the
magnitude (0.0066) and significance (p = 0.425) are not. The point estimate is
negative — opposite to the assigned +1 — but it is statistically
indistinguishable from zero, so it can neither **support** the hypothesis nor
serve as significant evidence that it **opposes** it. Per the rule "do not
flip after seeing results", the assigned direction +1 is retained and the
verdict is `insufficient`.

## Reasoning

- Economically, a traded-value spike is an attention/liquidity event. The
  assigned hypothesis (spike → higher future returns) implicitly assumes
  continuation of the accompanying price move. The diagnostics show the top
  decile of the factor is dominated by price-up/volume-up days (72%), i.e. the
  factor largely tags stocks that just rallied on heavy turnover — a
  short-horizon reversal-prone segment in A-shares. That is consistent with the
  slightly negative (though insignificant) mean IC.
- Both calendar years give negative mean IC, so the null result is not driven
  by one regime cancelling the other; there is simply no reliable positive
  relation to find in this panel at this horizon.

## Why negative evidence may be valid

A well-powered null is informative. With 467 daily observations and NW t =
-0.80, the data can rule out anything but a small effect: approximate 95%
confidence band for the mean RankIC is roughly [-0.023, +0.010] — it excludes
meaningfully positive values of the size usually considered tradable
(≥ 0.01–0.02). The test was pre-registered with a fixed definition (12-session
window, full-window requirement, no imputation), one trial, and no definition
shopping, so the failure is not an artifact of multiple testing or
specification search. Negative evidence here means: within the CSI500
membership over 2022–2023, at a 5-day horizon, traded-value spikes do **not**
predict higher future returns; if anything the sign leans the other way,
consistent with short-term reversal after heavy-turnover rallies.

## Limitations

- Single market (CSI500 members), single period (2022–2023), single horizon
  (5 days); the factor could behave differently at other horizons, in other
  universes, or in other regimes.
- The ratio is rank-identical to the trailing mean amount baseline
  (correlation 1.0), so this test cannot separate "spike" from "level of
  dollar volume"; a spike defined against a longer or exponentially weighted
  baseline might rank differently.
- RankIC with paired daily ranks is robust to outliers but the Newey-West
  lag (10) may not fully absorb all cross-day dependence in overlapping
  5-day return windows.
- Exploratory evidence only; no performance claims are made.
