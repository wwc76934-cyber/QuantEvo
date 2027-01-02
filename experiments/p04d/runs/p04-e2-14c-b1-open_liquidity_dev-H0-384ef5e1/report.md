# Report — Liquidity Instability Factor

## Hypothesis (pre-registered in notes.md before evaluation)
Higher instability of trading liquidity predicts **lower** 5-day returns (assigned direction **-1**).

**Signal:** 20-day rolling std of daily log Amihud price impact (|ret|/amount), orthogonalized
each day via cross-sectional OLS against (a) 20-day return volatility and (b) 5-day reversal
return. Orthogonalization was chosen up front so the signal is not repackaged volatility or
reversal; baseline rank correlations confirm it is distinct (vol10: 0.0001, ret5: -0.0052,
amount12: -0.0221).

**Falsifier (fixed in advance):** p > 0.05 → insufficient; significant positive mean IC →
hypothesis falsified; no post-hoc sign flips.

## Result
| metric | value | gate |
|---|---|---|
| days | 468 | ≥100 ✓ |
| mean RankIC | **+0.00795** | expected −; wrong sign |
| Newey-West t10 | 0.890 | — |
| two-sided p | 0.373 | >0.05 ✗ |

**Verdict: insufficient** (valid negative result). The point estimate is positive — opposite
to the hypothesized direction — but far from significant, so it does not even rise to a
falsification of the signed hypothesis; it is simply no evidence for it.

## Stability across regimes/years
- Annual mean IC: 2022 = +0.0008, 2023 = +0.0150. Both positive (wrong sign), both tiny;
  no year supports the hypothesis.
- Volatility regimes: high-vol days mean IC = −0.0049 (n=229) vs low-vol days +0.0185 (n=229).
  The sign flips across regimes — the opposite of a stable compensation story, and consistent
  with noise.

## Extreme signals vs narrative
Quintile mean 5-day returns are non-monotone (Q1 −0.178% … Q5 −0.064%; Q5−Q1 spread = +0.114%,
i.e. the *most* unstable-liquidity quintile did slightly *better*, opposite to the narrative).
Top-decile quadrant analysis: most common state is price_down/vol_down (33%), with price_up/vol_up
at 26% — extreme instability is not concentrated in the price-down/vol-up "liquidity dry-up"
cells my narrative required. The extremes do **not** match the economic story.

## Why this negative evidence is valid
- The test had real power: 468 daily observations, ~233k valid cells, 98.96% tradable coverage,
  and a pre-specified effect size gate (|mean| ≥ 0.01). A true effect of the hypothesized
  magnitude would very likely have produced |t| well above the observed 0.89.
- The construction was fixed before evaluation (notes.md), so there is no specification
  search to inflate the result; the single evaluation is not subject to multiple-comparison
  erosion.
- A null/wrong-signed result is informative: after removing volatility and reversal exposure,
  raw Amihud instability carries no detectable incremental weekly-return signal in this
  CSI500 panel — the "liquidity-instability risk premium" story is not supported at the
  5-day horizon in 2022–2023.

## Limitations
- Only two years (2022–2023), one market (CSI500 members), one horizon (5 days); the effect,
  if any, may live at other horizons or in other regimes.
- Amihud |ret|/amount is a coarse liquidity proxy; amount-based impact mismeasures stocks
  with infrequent trading, and log-std of a noisy ratio can inherit microstructure noise.
- Orthogonalization removes linear volatility/reversal exposure but not nonlinear or
  interaction effects; "incremental" is defined narrowly.
- Exploratory evidence only — no performance claims; a single insignificant result does not
  prove absence of any effect under all specifications.
