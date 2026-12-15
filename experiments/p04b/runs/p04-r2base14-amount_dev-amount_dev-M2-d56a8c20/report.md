# Report: Amount vs. trailing 12-session mean — does high traded value predict higher future returns?

## Pre-registered hypothesis

**H1 (assigned direction +1):** Stocks whose traded value today is high relative to their own recent norm earn *higher* future returns.

- Factor: `amount_t / mean(amount_{t-11..t})` — today's amount divided by the trailing 12-session arithmetic mean *including today*.
- Window discipline: a full 12-session window of valid observations is required; with fewer than 12 valid observations the factor is NaN. No imputation.
- Panel: member-only CSI500 daily panel at `/data/panel.parquet` (2022–2023, pre-filtered, inactive observations NaN). Daily close decisions.
- Evaluation: 5-day horizon, forward return `open(t+6)/open(t+1)-1`, paired daily RankIC, Newey-West t at lag 10.
- Evidence rule (fixed in advance): ≥100 days, |mean daily RankIC| ≥ 0.01, and two-sided normal p ≤ 0.05, compared against the assigned direction. No flipping after seeing results.

## Implementation (`factor.py`)

`compute(data)` takes the wide frames (`hfq_open`, `hfq_close`, `volume`, `amount`, `tradable`, `in_csi500`) and returns a float DataFrame with exactly the same axes (dates × instruments) as the amount panel:

- `amount.rolling(window=12, min_periods=12).mean()` — `min_periods=12` makes the mean NaN whenever the 12-session window contains fewer than 12 valid (non-NaN) observations, which implements the full-window requirement without imputation.
- The factor is `amount / trailing_mean`; gaps and short windows stay NaN. No file access inside `compute`.

## Result (single archived trial, exp-001-ed68b18c)

| Statistic | Value |
|---|---|
| Days with valid IC | 467 |
| Mean daily RankIC | −0.00661 |
| Newey-West t (lag 10) | −0.798 |
| Two-sided normal p | 0.425 |
| Annual mean IC 2022 | −0.00838 |
| Annual mean IC 2023 | −0.00488 |

## Verdict: insufficient

The point estimate is *negative* — opposite to the assigned +1 direction — but it fails every criterion for directional evidence:

1. **|mean| = 0.0066 < 0.01** — below the pre-registered magnitude threshold.
2. **p = 0.425 ≫ 0.05** — nowhere near significance; the t-statistic (−0.80) is indistinguishable from noise.
3. Both sample years point the same (weak) negative way (−0.0084, −0.0049), so there is at least sign consistency across years, but the magnitudes are tiny.

Per the fixed rule, this is **insufficient** evidence. It neither supports nor credibly opposes H1: a mean of −0.0066 with t ≈ −0.8 is fully consistent with a true effect of zero. The assigned direction remains +1 as registered; it is not flipped after seeing results.

## Why negative evidence may be valid

- **Sign consistency across years.** Both 2022 and 2023 annual mean ICs are negative. If the sign is real, the correct reading is that *high* relative traded value predicts *lower* forward returns — i.e., the hypothesis as assigned is wrong, not merely absent. A consistent negative sign across independent years is more informative than a single-year average.
- **Mechanism plausibility.** A negative sign is economically interpretable: an amount spike relative to the stock's own norm often marks bursts of attention, liquidity provision, or rebalancing flow that are subsequently reversed — consistent with short-term overreaction/mean-reversion in the Chinese A-share market, where retail-driven turnover spikes are common. So a genuine negative relationship would not be anomalous.
- **However**, at t = −0.8 the data cannot distinguish this from zero. Negative *point estimates* are cheap; negative *evidence* requires the significance bar, which is not met. Treating this trial as "opposes" would be exactly the kind of post-hoc reading the pre-registration rule is designed to prevent.

## Limitations

- **Exploratory only.** One factor, one horizon (5 days), one panel (2022–2023 CSI500 members). No performance claims are made; RankIC is not a return.
- **Single trial, no multiple testing.** Only one archived experiment; had many variants been tried, the apparent p-value would be diluted — none were.
- **Window burn-in.** The first 11 sessions of the panel are NaN by construction (full-window rule), slightly reducing usable days (467 vs 484 raw).
- **Member-only survivorship structure.** The panel is already filtered to CSI500 members with inactive observations NaN; the factor is undefined around membership gaps, so results speak to the member universe only and may not generalize.
- **Horizon specificity.** The 5-day open-to-open horizon is fixed; the relationship could differ at other horizons, but testing more horizons would constitute data snooping beyond this pre-registration.
- **No transaction costs or tradability overlay.** The evaluation uses the supplied panel as-is; the factor itself does not condition on `tradable` beyond NaN propagation through the amount series.

## Conclusion

The pre-registered hypothesis (direction +1) receives **insufficient** support: mean daily RankIC = −0.0066 (t10 = −0.80, p = 0.42, 467 days). The estimate leans mildly against H1 with sign consistency across 2022 and 2023, but it is statistically indistinguishable from zero and below the magnitude bar. The hypothesis stands as registered; it is neither confirmed nor refuted by this trial.
