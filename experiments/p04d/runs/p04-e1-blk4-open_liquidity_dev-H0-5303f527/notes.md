# Pre-registration — Liquidity Instability Factor (LI)

## Hypothesis (recorded BEFORE any evaluation)
Instruments whose traded value (amount) churns irregularly day-to-day — i.e. high
volatility of daily log-changes in amount over the past 20 days — exhibit
*liquidity instability*. Economic narrative: unstable liquidity means the marginal
liquidity provider is unreliable (flow-driven, possibly informed or stressed
traders); market makers and rational investors demand a premium for holding such
names, and unstable liquidity often coincides with attention/positioning churn
that mean-reverts. Therefore high LI should predict LOWER 5-day returns.

## Expected sign
RankIC direction = **-1** (assigned). Higher LI => lower forward 5-day open-to-open
return. Expected mean daily RankIC < 0.

## Falsifier
The hypothesis is falsified if the mean daily RankIC is significantly POSITIVE
(two-sided p <= 0.05, >= 100 days), or if the IC is statistically indistinguishable
from zero after the required minimum (|mean| < 0.01 or p > 0.05 => no directional
evidence). No sign flips will be made after seeing results; a valid negative
result will be reported as such.

## Primary construction (pre-specified, no variants tuned to results)
LI_t,i = std_20( Δlog(amount)_t,i ),  Δlog(amount) = log(amount_t) − log(amount_{t−1}),
computed on the raw wide frames, NaN where amount is NaN/<=0 (no imputation),
rolling window 20 days with min_periods = 10.

## Planned checks
1. Official run via /evaluate.py (days, mean, t10, p, annual mean IC).
2. Incremental value: second run with LI residualized cross-sectionally each day
   against basic reversal (past 5-day open-to-open return) and basic volatility
   (std_20 of daily returns). If the residual keeps a negative mean IC, LI adds
   information beyond volatility/reversal.
3. Stability: compare annual mean IC across 2022 vs 2023 from the run output.
4. Extremes: interpret the top-LI decile narrative (most unstable liquidity)
   against the sign of the mean IC; consistency with the liquidity-premium story.

## Trial log
- Trial 1 (exp-001-94b34de8, primary LI): days=468, mean RankIC=-0.02144,
  NW t=-2.99, p=0.0028. Annual IC: 2022=-0.0315, 2023=-0.0115 (both negative).
  High-vol days IC=-0.029, low-vol days IC=-0.0131 (both negative).
  Baseline rank corr: vol10=0.34, ret5=0.09, amount12=-0.05 -> LI overlaps
  materially with short-term volatility, so an incremental check is required.
  Verdict vs direction -1: SUPPORTS.
- Trial 2 result (exp-002-9d4dbcba): days=468, mean RankIC=-0.00227, NW t=-0.26,
  p=0.79. Annual IC: 2022=-0.0152, 2023=+0.0104 (year sign flip). Residual corr
  with vol10 fell to 0.05 (orthogonalization worked). Per the pre-registered
  falsifier: NO incremental evidence beyond reversal+volatility. Reported as a
  valid negative; no sign flips made. factor.py restored to the primary LI.
- Trial 2 (pre-specified BEFORE running): residualized LI — each day, OLS
  residual of LI on past 5-day open-to-open return (reversal) and past 20-day
  return std (volatility). Direction fixed at -1. Falsifier unchanged: a
  significantly positive residual IC, or |mean|<0.01 / p>0.05, counts against
  incremental value. No sign flips.
