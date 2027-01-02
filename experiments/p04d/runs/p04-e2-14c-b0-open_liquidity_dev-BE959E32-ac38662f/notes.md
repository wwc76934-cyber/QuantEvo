# Research notes — liquidity instability factor (LX)

## Hypothesis (recorded BEFORE any evaluation)
Daily measure of instability in trading liquidity: stocks whose day-to-day
trading liquidity (cash turnover) is unstable — large day-over-day swings in
log turnover, and spikes relative to their own recent norm — are harder to
exit, attract attention/informed churn, and tend to be overpriced at the
point of the liquidity burst. Therefore higher liquidity instability should
predict LOWER five-day forward returns.

## Factor (v1): LX = liquidity churn + spike intensity
- churn_t = mean over t-19..t of |log(amount_s / amount_{s-1})| (needs >=12 valid pairs)
- spike_t = mean over t-19..t of 1[amount_s > 3 * median(amount, t-59..t-20)] (needs >=30 valid days)
- LX = z-scored (cross-sectional, per day) churn + z-scored spike, computed only
  where both components exist; NaN elsewhere (no imputation).

## Expected sign
RankIC(LX, fwd 5d open-to-open return) < 0  →  direction = -1 (assigned).

## Falsifier (pre-registered)
If mean daily RankIC >= 0 (or |mean| < 0.01 with >= 100 days, i.e. no signal),
the overpricing narrative is falsified for this measure; I will NOT flip the
sign or salvage via recombination. A positive IC would instead support a
liquidity-risk-premium story (instability compensated by higher returns),
which contradicts the assigned direction.

## Incrementality plan (no sign flips allowed)
Baseline controls: 5-day reversal (-past 5d return) and 20-day volatility.
Check (a) IC of LX, (b) IC of LX orthogonalized to controls (cross-sectional
regression residual), (c) year-by-year IC stability, (d) extreme-decile
spread vs economic narrative (high-LX names should have poor forward returns
and elevated turnover spikes, not just high volatility).

## v2 plan (recorded BEFORE v2 evaluation, after seeing v1 stats)
v1 result: mean RankIC -0.02225, t10 -1.95, p=0.0508 (direction consistent,
significance just short), 2022 IC -0.053 vs 2023 +0.0015, high-vol regime
-0.047 vs low-vol +0.003. v1 correlates with vol10 (0.32), ret5 (0.23),
amount12 (0.37), so its IC may just mirror volatility/reversal/size.
v2 = LX residualized cross-sectionally each day against rank(vol10),
rank(ret5), rank(log amount 12d) — a "pure liquidity instability" factor.
Same hypothesis, same expected sign (-1), same falsifier (mean IC >= 0 or
|mean| < 0.01 over >=100 days falsifies). This run doubles as the
incrementality test: if v2 keeps a negative IC, instability carries
information beyond basic volatility/reversal; if v2 collapses to ~0,
v1's signal is explained by the controls and the verdict is insufficient.
No sign flips under any outcome.
