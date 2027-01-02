# Report: Trailing 15-session Amihud illiquidity vs 5-day forward returns

## Factor definition

For each instrument and session t:

```
illiq_t = |hfq_close_t / hfq_close_{t-1} - 1| / amount_t
factor_t = mean(illiq_{t-14..t})   # rolling(15, min_periods=15)
```

- `amount == 0` is replaced with NaN before division (so the cell is NaN, not inf).
- `min_periods=15` enforces a full 15-session window; any NaN inside the window
  (suspension, missing close/amount, first 14 sessions of a listing) yields NaN.
- No imputation; output is a float DataFrame with the same axes as the input
  wide frames, NaN for gaps.

## Test setup

- Panel: member-only CSI500, /data/panel.parquet, 2022–2023 (484 dates × 729
  instruments; inactive observations already NaN).
- Evaluation: `qe.evaluate(..., horizon=5)`, forward return
  open(t+6)/open(t+1) − 1, paired daily cross-sectional ranks → daily RankIC
  series; Newey-West t with 10 lags.
- Pre-registered decision: direction = +1 (higher illiquidity → higher forward
  returns). Not flipped after seeing results.

## Results (1 archived run, exp-001-4be637e4)

| Statistic | Value | Threshold | Pass |
|---|---|---|---|
| Valid days | 463 | ≥ 100 | yes |
| Mean daily RankIC | +0.04874 | \|mean\| ≥ 0.01 | yes |
| Newey-West t(10) | 4.0966 | — | — |
| Two-sided p | 4e-05 | ≤ 0.05 | yes |
| Annual mean IC 2022 | +0.0525 | — | — |
| Annual mean IC 2023 | +0.0451 | — | — |
| Q5 − Q1 5-day spread | +0.00409 | — | — |

Quintile mean 5-day returns are monotone in illiquidity (Q1 −0.352% → Q5
+0.057%), consistent with an illiquidity premium in this sample.

## Verdict: supports

The sign of the mean RankIC (+0.049) matches the assigned direction (+1), the
magnitude clears 0.01, and the Newey-West t of 4.10 (p ≈ 4e-05) clears 0.05
with 463 valid days. The effect is positive in both calendar years and in both
volatility regimes (high-vol 0.047, low-vol 0.049), so it is not driven by a
single subperiod.

## Why negative evidence may be valid (and here it is not)

A well-formed negative result is informative: if the factor had produced, say,
a mean RankIC of −0.05 with a large |t| over ≥100 days, that would constitute
genuine evidence *against* the hypothesized direction — the Amihud measure
proxies for volatility/liquidity shocks that can predict returns negatively
(e.g., reversal after liquidity-driven price pressure), and the pre-registered
direction would then be wrong. Rejecting the assigned direction is a valid
scientific outcome and should be recorded as `opposes` rather than hidden,
re-rolled, or direction-flipped post hoc. Conversely, small |mean| (< 0.01),
fewer than 100 days, or insignificant t would be `insufficient`, and a
degenerate factor (all-NaN) `unidentifiable`. In this run the evidence is
positive and significant, so the verdict is `supports`.

## Limitations

- **Exploratory only.** This is a single-sample, in-sample test on one
  universe (CSI500 members) over two years. No performance claim is made; no
  out-of-sample or transaction-cost analysis was performed.
- **Multiple testing / trials count.** Only 1 evaluate.py run was archived for
  this claim, but the broader research program involves many factor specs;
  a t of 4.1 would survive modest multiplicity correction, yet the exact
  family-wise burden is unknowable.
- **Confounders.** Amihud illiquidity is highly correlated with short-term
  volatility (baseline rank correlation with vol10 = −0.19 in the tool's
  baseline set; the factor itself is essentially |return|/amount). The
  measured predictiveness may partly reflect volatility or reversal effects
  rather than an illiquidity premium per se. No orthogonalization was done.
- **Microstructure.** `amount` (turnover value) scales with price level and
  free float; cross-sectional rank IC mitigates but does not remove size
  effects.
- **Sample breadth.** 2022–2023 only, one market regime pair; the annual ICs
  are similar (0.053 vs 0.045) but two years is short.
- **Survivorship/composition.** The panel is pre-filtered member-only data;
  index membership changes within the window are not modeled here.
