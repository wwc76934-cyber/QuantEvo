# Report: Short-term reversal under high vs low volatility regimes (CSI500, 2022–2023)

## Pre-registered hypothesis (notes.md, written before any evaluation)
H1: The 5-day reversal effect is stronger in the high cross-sectional
volatility regime. Rationale: liquidity-provision view of reversal —
high-volatility price moves contain a larger transient, non-informational
component and should revert more; quiet low-vol moves are more
information-driven and persist. Assigned direction: **+1** (higher factor →
higher 5-day forward return). Direction was never flipped.

## Final signal (factor.py, leak-free)
At date t, using only closes up to t:
- ret5 = close_t/close_{t-5} − 1; vol20 = std(daily returns, t−19..t)
- Cross-sectional z-scores (winsorized ±3): zr, zv
- **factor = −zr · max(zv, 0)** — reversal exposure only for stocks in the
  high-vol regime; low-vol stocks get 0. NaN preserved, no imputation.
- Evaluation window open(t+1)→open(t+6) shares no information with inputs.

## Results (evaluate.py, horizon 5, 458 IC days, 729 instruments)

| Run | Design | mean RankIC | NW t10 | p | 2022 / 2023 IC |
|-----|--------|------------|--------|-----|----------------|
| 1 | −zr·(0.5+max(zv,0)) | 0.00859 | 0.73 | 0.464 | +0.021 / −0.003 |
| **2 (final)** | **−zr·max(zv,0)** | **0.01043** | **1.374** | **0.169** | **+0.017 / +0.005** |
| 3 | −ret5/vol20 | 0.00574 | 0.46 | 0.645 | +0.023 / −0.010 |
| 4 (diagnostic) | plain −z(ret5) | 0.01091 | 0.90 | 0.367 | +0.026 / −0.004 |

### 1. Directional evidence — NOT REACHED (verdict: insufficient)
Final design: mean IC +0.01043 (sign consistent with assigned +1), but
NW t = 1.374, p = 0.169 > 0.05. Pre-registered bar (≥100 days ✓,
|mean| ≥ 0.01 ✓ barely, p ≤ 0.05 ✗) not met.

### 2. Regime difference — directionally supportive, not conclusive
- High-vol days (n=229): IC **+0.0186**; low-vol days (n=229): **+0.0022**.
  The same gap appears for plain reversal (run 4: +0.0245 vs −0.0056):
  reversal lives on high-volatility days and largely vanishes on quiet days.
  This is the most direct support for H1's core claim, but it is a
  descriptive split, not a significance test of the difference.

### 3. Stability across periods
Final design is sign-stable: 2022 +0.0168, 2023 +0.0045 (both positive),
whereas plain reversal flips negative in 2023 (+0.0255 / −0.0038). The vol
conditioning buys year-to-year stability, not mean strength.

### 4. Incremental value — effectively none
Plain reversal alone achieves mean IC 0.01091 ≥ conditioned 0.01043.
Vol conditioning does not add average predictive power in this panel; its
only observed benefit is cross-year sign stability (above).

## Stopping reason
Pre-registered rule (b): two design iterations exhausted (runs 2 and 3 after
run 1), plus a diagnostic baseline (run 4). Stopped without further fishing;
no post-hoc design changes after run 3.

## Negative / inconclusive findings (valid negative evidence)
- The vol-conditioned reversal is **not statistically significant** on this
  panel (p = 0.169). H1 is not confirmed.
- Vol-normalized reversal (run 3) was worse and year-unstable — rejected.
- **No incremental value** of vol conditioning over plain reversal in mean IC.

## Why this negative evidence may be valid
1. All trials (including the weaker run 1 and run 3) are archived and
   counted (trials = 4); no cherry-picking of runs — the reported numbers
   are the full record.
2. The direction was pre-registered and never flipped after seeing results.
3. The baseline comparison (run 4) was run through the same signed
   evaluation CLI, so the "no incremental value" conclusion rests on
   like-for-like statistics, not ad-hoc estimates.
4. The panel is complete and filtered (98%+ tradable coverage, 458 eval
   days), so low power from sparse data is not the binding issue — the
   effect, if present, is simply small (IC ~0.01) relative to daily noise.

## Limitations
- Only 2 years, one market (CSI500), one horizon (5d). Regime effects may
  be horizon- or period-dependent; 2023's near-zero reversal may reflect a
  specific microstructure environment.
- The high/low-vol day split is descriptive; a formal interaction test
  (e.g., pooled regression with day-fixed-effects × regime dummy) was not
  run and could resolve whether the day-regime IC gap is significant.
- Choosing run 2 as final among three designs introduces mild selection
  favorability; its mean IC (0.01043) is nonetheless below plain reversal's
  (0.01091), so no claim of superiority is made.
- Exploratory evidence only. No performance claims are made or implied.
