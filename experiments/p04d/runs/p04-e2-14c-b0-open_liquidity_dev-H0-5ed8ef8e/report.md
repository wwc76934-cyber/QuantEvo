# Report: Liquidity Churn Instability (LCI) factor

## Hypothesis (pre-registered in notes.md before evaluation)
Instability of trading liquidity — measured as the 20-day RMS of day-over-day changes
in log dollar volume (`amount`) — predicts LOWER 5-day forward returns
(open t+6 / open t+1 − 1). Assigned direction: **−1**.

To test *incremental* value, the raw churn measure was cross-sectionally orthogonalized
each day (OLS with intercept) against two basic controls:
- **vol20**: 20-day std of daily close-to-close returns (basic volatility)
- **rev5**: past 5-day return (basic reversal)

The traded factor is the residual. Post-orthogonalization baseline correlations are
small as intended (vol10: 0.05, ret5: 0.01, amount12: −0.06), so the IC reflects
liquidity instability not explained by volatility/reversal/level.

## Result (exp-001-3e2879f4, 466 decision days, 231,660 valid cells)
| statistic | value | pre-registered threshold |
|---|---|---|
| mean daily RankIC | **−0.00134** | need ≤ −0.01 |
| Newey-West t (10 lags) | −0.153 | need p ≤ 0.05 |
| two-sided p | 0.878 | — |
| verdict | **insufficient** | — |

The point estimate has the hypothesized sign but is an order of magnitude below the
evidence threshold and statistically indistinguishable from zero.

## Stability across years and regimes — NOT stable
- Annual mean IC: **2022 = −0.0137** (consistent with H1), **2023 = +0.0107** (sign flip).
- Volatility regimes: high-vol days mean IC = **−0.0167**, low-vol days = **+0.0133** —
  the sign flips with the regime. Any apparent effect is confined to high-volatility
  2022-like conditions and reverses elsewhere, so the signal is not a reliable
  property of the panel.

## Extreme signals vs. the economic narrative
The narrative was: extreme churn = speculative, inattentive flow → subsequent
underperformance. The data do not support it:
- Quintile spread Q5 − Q1 of mean 5-day return = **+0.00019** (≈ 0, slightly the
  *wrong* sign for the narrative).
- Among top-decile churn names, the dominant price/volume quadrant is
  **price_down_vol_down (34%)** — extreme churn is more often *liquidity evaporation*
  (volume collapsing alongside price declines) than speculative churn. This suggests
  the raw measure conflates two economically opposite states (speculative rotation vs.
  drying-up), which plausibly washes out the cross-sectional signal.

## Why this negative evidence is valid
- The hypothesis, expected sign, falsifier, and decision rule were recorded in
  notes.md **before** any evaluation; trials = 1 (no factor variants were tried after
  seeing results, no specification search, no sign flips).
- The falsifier was triggered exactly as pre-registered: |mean IC| < 0.01, p > 0.05,
  and sign instability across years/regimes. A pre-registered test that fails its own
  criteria is informative — it bounds the achievable incremental IC of this liquidity-
  instability construction at roughly |IC| ≲ 0.01 in this sample, which is useful
  against the common practice of mining until significance appears.
- The orthogonalization diagnostic confirms the null is not an artifact of the factor
  being a disguised volatility/reversal/level proxy.

## Limitations
- Single construction: 20-day window, RMS of log-amount changes; other instability
  definitions (turnover with free float, Amihud-residual churn, jump-count measures)
  are untested here.
- `amount` is dollar volume without share/float normalization; churn may proxy size
  mix effects imperfectly removed by linear controls.
- Sample: CSI500 members, 2022–2023 only, daily closes; results may not generalize to
  other universes or regimes.
- Exploratory evidence only; no performance claims are made.
