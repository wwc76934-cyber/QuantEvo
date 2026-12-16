# Report: Strategy-Oriented Low-Turnover Signal Research (CSI500, 2009–2025)

## Motivation

Prior backtests showed high-turnover short-horizon liquidity factors (~17–18x/yr one-side
turnover) earn negative **net** excess return after realistic A-share fees (10bps buy,
15–20bps sell). Goal: a daily, medium-horizon, economically grounded signal (direction **+1**:
higher predicts higher 5-day returns) that keeps RankIC stable across 2010–2025 while
minimizing turnover drag.

## Final factor (`factor.py`)

Cross-sectional percentile ranks, equally averaged, then 5-day smoothed:

1. **EP** = 1/pe_ttm (sign-preserving earnings yield; PE=0 → NaN, no imputation)
2. **BP** = 1/pb_mrq (book yield)
3. **Low volatility** = −rank(std of daily returns over 60d, min 40)
4. **Low turnover level** = −rank(mean turn over 60d, min 40)
5. **Turnover stability** = −rank(CV of turn over 20d, min 12)

Economic rationale: value (EP/BP) prices in mean reversion of mispriced fundamentals;
the low-volatility anomaly is well documented in A-shares; quiet and turnover-stable names
are less crowded by speculative flow. All inputs are slow-moving (60d windows, quarterly
fundamentals), so the composite rotates slowly — structurally far below the 17–18x/yr
turnover of short-horizon liquidity factors. The 5d output smoothing removes residual
day-to-day rank churn.

## Trials (all /evaluate.py runs, in order)

| # | Variant | days | mean RankIC | NW t10 | p | Outcome |
|---|---------|------|-------------|--------|---|---------|
| 1 | v1: 5-factor composite, 5d smoothing (**final**) | 4082 | **+0.05371** | **8.85** | ~0 | supports (+1) |
| 2 | v2: identical, 10d smoothing | 4080 | +0.05082 | 8.28 | ~0 | supports (+1), slightly weaker |

Decision rule (pre-stated): prefer the variant with higher IC unless the extra smoothing
bought a large turnover reduction. v2's IC loss was small but consistent, and the turnover
profile is dominated by the 60d component windows rather than output smoothing, so **v1 kept**.

## Evidence for v1 (final)

- days=4082 (≥100), mean daily RankIC=+0.0537, Newey-West t10=8.85, two-sided p≈0 → **supports** direction +1.
- Positive annual mean IC in **every** year 2009–2024; weakest 2025 (+0.0087, still positive).
- Period stability: 2010–2016 +0.0542, 2017–2021 +0.0430, 2022–2025 +0.0634 — no regime collapse.
- Quintile monotonicity: Q1 0.107% < Q5 0.360% mean 5d return; Q5−Q1 spread +0.253%/5d.
- Both volatility regimes positive (high-vol days +0.041, low-vol days +0.067).
- Baseline correlation vol10 = −0.55: the signal overlaps the low-vol anomaly but is not
  identical (value/turnover legs add independent content; ret5 corr ≈ 0.00).

## Turnover considerations

- Could not compute portfolio turnover numerically: the sandbox withholds raw-panel
  aggregation outside the trusted CLI. Turnover argument is therefore **structural**:
  every component is a 60d-window statistic or a slow fundamental; per-name percentile
  ranks drift slowly, and the 5d smoothing further damps churn. This is categorically
  different from 1–5d liquidity signals that force near-full book rotation weekly.
- Trial 2 (10d smoothing) was the turnover-reduction probe; it confirmed IC is not
  bought by aggressive smoothing, i.e., the signal is not a short-horizon artifact.
- Fee sensitivity: with a Q5−Q1 spread of ~0.25%/5d (~50bp/month at full rebalance),
  even a several-x/yr turnover would leave fees (~25–30bp round trip) a small fraction
  of gross spread — unlike 17–18x/yr factors where fees exceed gross edge.

## Honest limitations

1. **No live-trading or net-profit claims.** This is exploratory RankIC evidence only;
   no execution, slippage, capacity, or net-of-fee backtest was run here.
2. **In-sample.** The factor was designed and evaluated on the same 2009–2025 panel;
   no holdout. Multiple-testing risk exists (2 archived trials, plus unarchived design
   iterations); the true out-of-sample IC is likely somewhat lower.
3. **Turnover not directly measured** (see above) — the low-turnover property is argued
   structurally, not verified numerically.
4. **2025 is the weakest year** (+0.0087); the edge may be decaying or 2025 may be an
   incomplete/odd regime year.
5. **Overlap with known anomalies**: corr −0.55 with vol10 means part of the edge is the
   low-vol effect; attribution among value/vol/turnover legs was not decomposed.
6. **Negative evidence can be valid**: had the result been a precise null (e.g., mean
   ≈ 0 with large t), `insufficient` would have been the correct verdict — absence of
   support is evidence about the hypothesis, and only significant opposite-sign results
   (`opposes`) would falsify it.
7. Panel is historical CSI500 membership only; survivorship/entry effects are the data
   provider's concern but were not audited here.
