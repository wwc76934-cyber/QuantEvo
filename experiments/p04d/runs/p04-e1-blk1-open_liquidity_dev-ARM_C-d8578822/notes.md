# Research notes — liquidity instability factor (pre-registered)

## Hypothesis (recorded BEFORE any evaluation)
Intraday-to-daily instability of trading liquidity — operationalized as the short-window
volatility of daily changes in Amihud illiquidity (|return|/amount) — is a state variable
for the market-making/limit-order environment. Stocks whose liquidity provision conditions
are churning (erratic Amihud, not just high Amihud) carry elevated execution-cost and
adverse-selection risk that is not yet in price. Risk-averse investors demand compensation,
so these names should underperform over the next five days, beyond what plain price
volatility or short-term reversal already capture.

## Operational definition
- amihud_t = |ret_t| / amount_t, ret_t = hfq_close_t / hfq_close_{t-1} - 1
- d_t = log(1 + 1e9 * amihud_t) - log(1 + 1e9 * amihud_{t-1})   (log change, scale-stable)
- factor = rolling std of d_t over the last 5 days (min_periods=4), then cross-sectionally
  winsorized at the 1%/99% rank space is NOT used here — raw value returned; ranking is
  done by the evaluator.

## Expected sign
Direction assigned: -1. Higher instability => LOWER 5-day forward return
(open t+6 / open t+1 - 1) => negative daily RankIC.

## Falsifier
If the daily RankIC of the factor is significantly POSITIVE (mean >= +0.01, p <= 0.05,
days >= 100), the economic narrative is falsified. If IC is indistinguishable from zero
(|mean| < 0.01 or p > 0.05), the factor has no incremental predictive content and the
result is reported as `insufficient` — a valid negative result. No sign flips after
seeing results.

## Incremental-value check (planned)
Orthogonalize the factor cross-sectionally each day against two baselines:
(a) 5-day realized volatility of close-to-close returns, (b) 5-day reversal
(past 5-day return). If the residual factor loses all IC, the signal is just
vol/reversal in disguise.

## Regime stability (planned)
Split the daily IC series by calendar year (2022 vs 2023) and by high/low
cross-sectional dispersion regimes; check sign consistency.
