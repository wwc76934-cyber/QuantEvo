# Research notes — liquidity instability factor (LIQ-INSTAB)

## Hypothesis (registered BEFORE any evaluation)
Stocks whose traded-value (amount) path is unstable day-to-day — large day-over-day swings in
log trading value over the past 10 sessions — are stocks whose liquidity is unreliable.
Unreliable liquidity commands a risk/attention discount: such names should UNDERPERFORM over the
next five days. The signal is the rolling 10-day standard deviation of daily changes in log(amount),
cross-sectionally residualized against (a) past 5-day return (reversal) and (b) past 10-day
return volatility, both in cross-sectional rank space, so the evaluated signal is the component
of liquidity instability INCREMENTAL to basic volatility/reversal.

## Expected sign
Assigned direction = -1. Higher instability should predict LOWER 5-day forward returns,
i.e. expected daily RankIC mean is NEGATIVE (sign(mean IC) == -1).

## Falsifier (pre-registered)
- The directional hypothesis is FALSIFIED if the evaluated factor shows a statistically
  significant POSITIVE mean RankIC (days>=100, |mean|>=0.01, p<=0.05, sign=+1) -> verdict "opposes".
- A precise null (|mean|<0.01 or p>0.05) does NOT falsify the sign; it yields "insufficient"
  (absence of support, not opposite evidence). No post-hoc sign flips either way.

## Design details (fixed a priori)
- Window 10 days, min_periods 6; no imputation; NaN wherever amount history is insufficient
  or inputs are NaN (inactive observations stay NaN).
- Residualization: per-date OLS of cross-sectional pct-ranks of the instability measure on
  pct-ranks of reversal and volatility (with intercept). Residual is the submitted factor.
- Evaluation: /evaluate.py, horizon=5, daily RankIC, Newey-West t with lag 10.

## Hypothesis #2 (registered BEFORE second evaluation, after seeing exp-001 null)
Variant with a sharper economic story: DOWNSIDE liquidity instability. Symmetric swing size may
be the wrong statistic — what hurts holders is the liquidity DRY-UP (can't exit without impact).
Measure: rolling 10-day std of daily Δlog(amount) computed over CONTRACTION days only
(Δlog(amount) < 0, min 2 such days in window), cross-sectionally residualized against the same
rank-space controls (past 5d return, 10d return vol). Same expected sign: NEGATIVE RankIC
(direction -1). Falsifier unchanged: significant positive IC -> "opposes"; precise null ->
"insufficient". exp-001 (symmetric version) is retained as a reported robustness point; no sign
flips, and a null on this variant will be reported as insufficient.

## Regime/year stability plan
Split the returned IC series by calendar year (2022 vs 2023) and by simple volatility regime
(above/below median trailing market vol day) and report per-subperiod mean IC in report.md.
