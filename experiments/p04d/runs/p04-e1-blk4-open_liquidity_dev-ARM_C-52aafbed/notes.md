# Research notes — liquidity instability factor (LIQ-INST v1)

## Hypothesis (pre-registered before any evaluation)
Days with unstable trading liquidity (large day-to-day dispersion in turnover
over the trailing week) reflect disagreement/uncertain price discovery.
Stocks whose liquidity is churning tend to underperform over the next week,
either because instability coincides with informed/pressured trading or
because liquidity-risk shocks carry a negative premium at short horizon.

## Factor
LIQ-INST v1 = coefficient of variation of daily `amount` over the trailing
5 sessions: rolling std / rolling mean (full 5-day window required, no
imputation, NaN where the window is incomplete or the mean is non-positive).

## Expected sign
Assigned direction: -1. Higher instability should predict LOWER 5-day
forward returns, i.e. daily RankIC (factor vs open(t+6)/open(t+1)-1) is
expected NEGATIVE (mean < 0).

## Falsifier
If, with >= 100 evaluation days, the mean daily RankIC is >= +0.01 in
magnitude with two-sided p <= 0.05 (i.e. a significant POSITIVE IC), the
hypothesis is falsified. A precise null (|mean| < 0.01 or p > 0.05) counts
as absence of support (verdict `insufficient`), not falsification.

## Pre-registration for run #2 — LIQ-INST v2 (incremental test)
Same hypothesis and expected sign (direction -1, negative RankIC). Factor:
cross-sectional OLS residual of LIQ-INST v1 on same-day basic volatility
(10d std of daily returns) and reversal (past 5d return), computed per date.
Purpose: test incremental value beyond volatility/reversal. Same falsifier:
significant IC with the WRONG sign (positive, |mean|>=0.01, p<=0.05)
falsifies; a null means no incremental value (insufficient). No sign flips.

## Evaluation plan
1. Run /evaluate.py on LIQ-INST v1 (horizon 5).
2. Check stability via per-year mean IC (2022 vs 2023) from the run output.
3. Discuss incremental value vs basic volatility/reversal in report.md
   (qualitative + sign/robustness reasoning; no post-hoc sign flips).
