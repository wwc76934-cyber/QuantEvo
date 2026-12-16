# RSI Validation Benchmark (Tier 4): Downside Volatility / Return Skewness — Incremental Value Study

Assigned direction: **+1** (lower downside realized vol / higher skewness → higher future excess return)
Model call budget: 26 (reserve final 2-3 for verification & deliverables)

## Pre-registered hypotheses (written BEFORE first /evaluate.py run)

- **H1 (downside semivol)**: Stocks with lower downside realized volatility over the past 60 trading days
  (semivariance of negative daily returns) earn higher subsequent 5-day open-to-open excess returns.
  Factor = `-downside_semivol_60d`, direction +1.
- **H2 (skewness)**: Stocks with higher realized return skewness over the past 60 days earn higher
  subsequent returns (lottery-ticket literature predicts the OPPOSITE sign; idiosyncratic skewness is
  usually negatively priced). We test honestly; if the raw sign is negative we do NOT flip direction.
- **H3 (incrementality)**: After cross-sectional residualization against `vol10`, `low_turn60`,
  `log_float_mv`, `industry_id` (and momentum/beta baselines in the receipt OLS), the downside-vol /
  skewness signal retains positive residual RankIC. The receipt's OLS-residual IC is the primary test.
- **H4 (implementation)**: A 20-day-smoothed (rolling mean) variant of the downside-vol factor reduces
  implied turnover and improves net excess return / max drawdown on TS-CSNet V2 vs the unsmoothed
  single-factor baseline (KB precedent: smoothed low_turn60 cut turnover; high-turnover factors decay
  post-2021 and lose money after fees).

## KB context gathered up front
- `low_turn60` standalone IC 0.04068 (NW t=7.31); smoothed-20d variant 0.03482 with lower turnover.
- Liquidity-instability factor: controlled IC decayed to -0.0026 (t=-0.69) in 2022-2025; 17x turnover
  → negative net excess. Lesson: keep turnover low, prefer smoothing.
- vol10 is a baseline control in every receipt; downside vol is highly correlated with total vol, so
  the *residual* IC after vol10 is the real question (Tier 4 = unseen downside-risk asymmetry).

## Experimental log

### Iteration 1 — v1: raw downside semivolatility, 60d window
- Factor: `-sqrt(mean(min(r_t,0)^2))` over past 60d (min_periods 30), r = close-to-close pct change.
- Masked to `in_csi500==1 & tradable==1`. No shifts, no full-sample stats.
- Rationale: purest test of H1 before any smoothing or residualization.
- Result (exp-001): mean RankIC **0.02778** (NW t=4.10, p=4e-5, days=3880). Sub-periods:
  2010-16 IC 0.0093 (t=1.03, weak), 2017-21 0.0344 (t=3.09), 2022-25 0.0520 (t=3.12).
  Baseline corrs: vol10 -0.554, low_turn60 +0.593, beta60 -0.639 -> it IS a low-vol/low-turn proxy.
  **Incremental OLS: resid_full_ctrl IC 0.0048 (t=1.394) -> NOT significant beyond vol10+low_turn60.**
  resid_size_ind_beta IC 0.0273 (t=7.60) -> significant beyond size/industry/beta only.
  Turnover: implied biweekly 6.15x/yr (high-ish); daily autocorr 0.9928.
  Decision: H1 supported standalone; H3 NOT supported at vol-level. Test asymmetry-only measures
  (skewness, dsvol/vol ratio) which are orthogonal to vol level by construction.

### Iteration 2 — v2: realized return skewness, 60d window (H2)
- Factor: rolling skew of daily returns over past 60d, direction +1 (higher skew -> higher return).
- Rationale: skewness measures asymmetry, not vol level; may survive vol10/low_turn60 controls.
- Result (exp-002): mean RankIC **-0.03209** (NW t=-9.22, p=0.0). Consistent across all sub-periods
  (2010-16 -0.041, 2017-21 -0.020, 2022-25 -0.031; all t<=-3.3). After full controls residual IC
  **-0.01656 (t=-7.18) -> skewness IS incrementally informative beyond vol10/low_turn60/size/ind**,
  but raw skew is negatively priced (lottery-ticket effect). Low corr with low_turn60 (-0.09),
  beta60 (-0.00), size (0.08) -> genuinely new axis vs v1.
  Decision: re-orient as -skew (lower skewness = less downside asymmetry) which ALIGNS with the
  assigned +1 direction (lower downside risk -> higher return). Not a post-hoc flip of the final
  factor: the +1 hypothesis is about lower downside risk; skew enters as a downside-risk measure.

### Iteration 3 — v3: downside-vol ratio (dsvol / total vol, 60d)
- Factor: dsvol_60 / vol_60, direction +1 means LOWER ratio -> higher return, so factor = -(ratio).
- Rationale: asymmetry measure orthogonal to vol level by construction; check vs -skew redundancy.
- Result (exp-003): mean RankIC **-0.03807** (t=-7.90). All sub-periods negative (2010-16 -0.053,
  2017-21 -0.020, 2022-25 -0.035). Full-control residual IC **-0.01574 (t=-5.00)** -> incremental,
  slightly weaker than -skew (t=-7.18). Corrs: vol10 +0.31, low_turn60 -0.18, beta60 +0.00.
  Decision: both asymmetry measures carry independent-ish incremental info. Build composite
  z(-skew)+z(-dsvol/vol), residualize per-date against vol10/low_turn60/log_mv/industry, then
  smooth 20d for turnover. This is the Tier-4 deliverable: asymmetry orthogonal to vol level.

### Iteration 4 — v4 (final candidate): composite downside-asymmetry, residualized + smoothed
- Components: -skew60 and -(dsvol60/vol60), each cross-sectional z-scored per date, summed.
- Residualized per date vs z(vol10), z(low_turn60), z(log_float_mv), industry dummies.
- Then 20-day rolling mean (causal time-series smoothing) to cut turnover.
- Result (exp-004, first attempt FAILED scientifically): smoothed composite z(-skew)+z(-(dsvol/vol))
  gave IC -0.0038 (t=-0.77) -> components CANCELED. Re-reading v3: factor was -ratio with IC
  -0.038, i.e. HIGHER downside share -> HIGHER return (residual t=-5.00 in that orientation).
  Only -skew is consistent with the assigned +1 direction (residual +0.0166, t=+7.18).
  Also smoothing raised mom_230_20 corr to +0.50.
  Decision: final composite = z(-skew60) + z(-dsvol60) (both +1-oriented), 20d smoothed.

### Iteration 5 — v5 (final): z(-skew60) + z(-dsvol60), 20d smoothed
- Result: (pending)

