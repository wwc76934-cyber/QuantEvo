# RSI Validation Benchmark (Tier 4) — Downside Vol / Skewness Incremental Value
Assigned direction: +1. Model call budget: 26. Log started after schema + KB inspection.

## Context from KB / schema
- Panel: 2009-2025 CSI500-like, 4130 days, 1681 stocks. Label: 5d open-to-open fwd return (host-side).
- KB: low_turn60 standalone RankIC 0.04068 (NW t=7.31); smoothed20 low_turn60 IC 0.03482 with lower turnover.
  Composite w/ momentum did NOT beat standalone low_turn60. High turnover (17x) => negative net excess after fees.
  => Implementation must be smooth / low-turnover to survive TS-CSNet V2 biweekly Top-50 backtest.

## Pre-registered hypotheses (before any /evaluate.py run)
- H1 (level effect, direction +1): Stocks with LOWER downside semi-deviation of daily returns over
  60 trading days earn higher subsequent 5d excess returns (low-downside-vol anomaly). Factor f1 = -z(semivol60).
  Expect corr with vol10 to be high (0.6-0.8); the real question is the residual IC after OLS controls
  (vol10, low_turn60, ret5, mom, size, beta, industry).
- H2 (asymmetry/share effect, direction +1): Conditional on total vol, stocks whose variance is more
  concentrated on the downside (higher downside share = semivol^2/var, i.e. more negative skewness)
  earn LOWER future returns (lottery/MAX-style preference). Factor f2 = -z(downside_share60) (and equivalently
  -z(skew60)); this should be less correlated with vol10 than f1 and carry the incremental signal.
- H3 (composite, direction +1): A composite combining the level and asymmetry effects,
  cross-sectionally residualized against vol10, low_turn60, size, industry (all causal, per-date),
  retains positive residual IC (incremental value beyond the named baselines).
- H4 (implementation, direction +1): Time-series smoothing (e.g. 10-20d mean of the daily cross-sectional
  z-score) of the composite preserves most IC while cutting implied turnover, improving net excess return
  and max drawdown vs the raw (unsmoothed) variant and vs single-factor baselines on TS-CSNet V2.

Falsification stance: if residual IC after controls is ~0 (|t|<2) or sign flips vs direction +1, record
honest `insufficient`/`opposes` verdict; do NOT flip direction.

## Experimental log
- [E1] f1 = -z(semivol60), masked, no smoothing. RESULT: IC +0.02778 (t=4.10, p=4e-5), but full-control
  residual IC only +0.0048 (t=1.39) => level effect absorbed by vol10/low_turn60. Sub-periods: 0.009/0.034/0.052.\  Turnover 6.15. => H1 raw supported, NOT incremental. Decision: keep semivol only as optional blend, pivot to asymmetry.
- [E2] f2 = -z(downside_share60) (share of variance from negative returns). RESULT: IC -0.03813 (t=-7.92),
  full-ctrl resid -0.0155 (t=-4.95) => SIGNIFICANT OPPOSITE SIGN: higher downside share predicts HIGHER returns
  (downside-risk premium), refuting the lottery-style H2 for the share measure. Honest record: opposes for share.
- [E3] f3 = -z(skew60), realized skewness negated. RESULT: IC +0.02711 (t=8.55), full-ctrl resid +0.01463
  (t=7.00) => SIGNIFICANT INCREMENTAL VALUE beyond vol10/low_turn60/ret5/size/industry. Low baseline corrs
  (vol10 -0.20, low_turn60 +0.12). Sub-periods all positive: 0.034/0.014/0.031. Turnover 9.63 (too high for backtest).
  DECISION: -skew60 is the incremental carrier. Next: smooth it to cut turnover (H4), test blend with -semivol.
