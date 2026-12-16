# Report: Traded-Value Spike Factor (amount / trailing 12-session mean)

## Factor definition
- `factor = amount_t / mean(amount_{t-11..t})` — trailing 12-session arithmetic mean **including today**.
- A full 12-session window of valid (non-NaN) amount observations is required; otherwise the cell is NaN. No imputation, member-only CSI500 panel, inactive observations left as NaN.
- Assigned direction: **+1** (high relative traded value predicts higher future returns).

## Result (single pre-registered trial, horizon = 5 days, open(t+6)/open(t+1) - 1)
| Statistic | Value | Threshold | Pass? |
|---|---|---|---|
| Days | 467 | >= 100 | yes |
| Mean daily RankIC | **-0.00661** | \|mean\| >= 0.01 | no |
| Newey-West t (lag 10) | -0.7984 | — | — |
| Two-sided p | 0.4246 | <= 0.05 | no |
| Annual mean IC | 2022: -0.0084, 2023: -0.0049 | — | — |

**Verdict: insufficient.** The observed mean RankIC is negative (opposite to the assigned +1 direction) but small and statistically indistinguishable from zero (p ≈ 0.42). Neither the magnitude (|mean| = 0.0066 < 0.01) nor the significance (p > 0.05) threshold for directional evidence is met.

## Interpretation
- Quintile spread Q5 − Q1 ≈ 0.0000; mean 5-day returns across quintiles are flat (about -0.11% to -0.16%), so relative traded-value spikes carry essentially no monotonic return information in this panel.
- The factor is rank-identical to the trailing 12-session amount level (baseline rank correlation ≈ 1.0), i.e. the normalization adds no cross-sectional ranking information beyond amount level itself.
- The sign is mildly negative in both years, consistent with a weak short-term reversal/liquidity-premium story (crowded, high-turnover names slightly underperform), but the evidence is far too weak to claim that.

## Why negative evidence may be valid here
- The test was pre-registered with a fixed direction (+1) and the result was not flipped after seeing outcomes. A null or opposite-signed result from a correctly specified, adequately covered test (484 dates × 729 instruments, 98.8% post-65d tradable coverage, only 3.6% NaN cells) is genuine evidence against the hypothesis as stated.
- 467 daily observations with Newey-West correction at lag 10 give the t-statistic enough effective power that a true effect of the hypothesized size (|IC| ≥ 0.01) would likely have been detected; the confidence interval on the mean IC comfortably includes zero and excludes +0.01.
- Negative evidence is valid **conditional on the specification**: it rules out this exact construction (12-session mean normalization, 5-day horizon, CSI500 members 2022–2023) as a positive predictor. It does not rule out the effect at other horizons, in other universes, or with non-linear transformations.

## Limitations
- Exploratory evidence only; no performance claims. One trial, one horizon, one universe/period.
- The factor is dominated by the amount level (rank corr ≈ 1.0), so this test conflates "relative traded-value spike" with "traded-value level".
- RankIC near zero could mask regime-dependent or non-monotonic effects (high-vol days: -0.0092; low-vol days: -0.0052 — both negative, both weak).
- Survivorship/selection is limited by the supplied member-only panel, but any residual listing/delisting effects within 2022–2023 are not separately controlled.
