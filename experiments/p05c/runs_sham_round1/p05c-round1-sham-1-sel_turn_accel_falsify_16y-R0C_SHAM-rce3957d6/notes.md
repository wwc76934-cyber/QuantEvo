# Research Notes — sel_turn_accel_falsify_16y (Tier 3)

## Pre-registered Hypotheses (written BEFORE any /evaluate.py run)

**H1 (primary, assigned direction +1):** Short-term turnover acceleration
`accel = turn.rolling(5).mean() / turn.rolling(20).mean()` computed causally on the
CSI500 active universe (`in_csi500==1 & tradable==1`) has POSITIVE 5-day RankIC
(rising turnover predicts HIGHER 5-day open-to-open forward returns).

**H2 (falsification check, pre-registered):** Given KB evidence that `low_turn60`
carries positive IC ~0.04 (t≈7.3, LOW turnover → higher returns) and that
liquidity-instability / high-turnover legs decayed post-2021 and failed after fees
(fk-p05a, fk-p05b), I expect H1 may FAIL or show OPPOSITE sign. If
`direction * mean <= -0.01` with p<=0.05, verdict = `opposes`. Never flip direction.

**H3 (confound check):** Any apparent alpha of `accel` may be confounded with
`low_turn60` (level of turnover) and `vol10`. Test via receipt baseline
correlations + cross-sectional OLS residual IC. If raw IC is significant but
residual IC collapses, the acceleration signal has no incremental value.

**H4 (tradability):** Acceleration ratios are fast-moving → high implied turnover.
Strategy must survive 0x/1x/2x fee stress via /tools/backtest.py. Prior expectation
from KB (17x one-way turnover legs lost -8.8% net at 1x fee): likely fails 2x.

## Experimental Log

### Iteration 0 — environment scan
- Schema: real_16y panel, 2009-01-05 → 2025-12-31, 4130 days, 1681 stocks, `turn` available.
- KB priors: low_turn60 standalone IC 0.04068 (t=7.31); low-turn+skip-mom EW composite
  works via suppression; high-turnover legs decay post-2021 and fail fees.

### Iteration 1 — primary spec (pre-registered H1)
- factor.py: `accel = SMA5(turn)/SMA20(turn)` (min_periods 3/10), masked to active universe,
  purely backward-looking. No shifts, no full-sample stats.
- Decision rule (pre-registered): supports iff days>=100 & dir*mean>=0.01 & p<=0.05;
  opposes iff dir*mean<=-0.01 & p<=0.05; else insufficient. No post-hoc direction flip.
- Result: PENDING

### Final status
- Gateway timeouts prevented a signed receipt; verdict recorded as `insufficient` with trials=0. See report.md.
