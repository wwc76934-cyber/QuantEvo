# Report: Price-Volume Concordance Factor (CSI500, 2022–2023)

## Hypothesis (pre-registered in notes.md, before any run)
Rolling 10-day correlation between daily returns and daily log-volume changes
("量价齐升" concordance) predicts HIGHER 5-day forward returns (assigned direction +1).
Falsification condition: mean RankIC <= 0 or t10 insignificant.

## Result (trial 1, no post-hoc changes)
- Days: 468 | Mean daily RankIC: **-0.0194** | Newey-West t (lag 10): **-2.194** | p ≈ 0.028
- Verdict vs assigned +1: **opposes** (statistically significant negative).

## Validity checks
- **No look-ahead**: factor at t uses window t-9..t only; forward return is open(t+6)/open(t+1)-1.
- **Axes**: output is exactly dates x instruments of the panel; gaps left NaN, no imputation.
- **Top-decile quadrant composition** (returns × volume direction, sample day):
  up&vol-up 39%, up&vol-down 14%, down&vol-up 4%, down&vol-down 43% (panel avg up&vol-up ≈15%).
  The top decile is exactly the concordant/accumulation population the narrative targets —
  the factor measures what it claims; it is the market's pricing that is inverted.

## Interpretation
Volume-confirmed price moves in CSI500 coincide with short-term momentum and elevated
turnover, which are known to **reverse** in Chinese small/mid caps (lottery-demand,
liquidity-driven mean reversion). So concordance predicts *lower* 5-day returns —
the opposite sign of the assigned hypothesis.

## Why negative evidence is valid here
The hypothesis was registered with an explicit falsification condition before evaluation,
the factor was run once (trials=1), no parameters were tuned after seeing results, and the
sign test is significant at p<0.05 with 468 days. A significant IC of the opposite sign is
informative: it falsifies the +1 claim rather than being "no signal". Flipping the
hypothesis now would be post-hoc data mining; the honest verdict is **opposes**.

## Limitations
- Single 2-year window (2022–2023), one universe (CSI500 members); regime-specific.
- RankIC magnitude (~2%) is exploratory; no transaction costs, no tradability filter beyond panel.
- Pearson correlation on 10 points is noisy; a rank-based window might differ.
- Exploratory evidence only — no performance claims.
