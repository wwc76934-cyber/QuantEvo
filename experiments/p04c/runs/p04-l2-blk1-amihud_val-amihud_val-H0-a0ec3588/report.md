# Report: Trailing 15-Session Amihud Illiquidity vs. 5-Day Forward Returns

## Factor definition
- Per instrument and date: daily ratio `|hfq_close / hfq_close.shift(1) - 1| / amount`.
- `amount == 0` (and NaN amount/return) treated as NaN; no imputation anywhere.
- Factor = arithmetic mean of that ratio over the trailing 15 sessions, requiring a
  full 15-session window (`rolling(15, min_periods=15)`), so the first 15 sessions
  of each listing are NaN by construction.
- Output: float DataFrame, dates x instruments, same axes as the input panels.

## Test setup
- Panel: member-only CSI500, 2022-2023, 484 dates x 729 instruments; inactive
  observations already NaN.
- Evaluation: daily RankIC vs. 5-day forward return `open(t+6)/open(t+1) - 1`,
  paired daily ranks; significance via Newey-West t with 10 lags.
- Assigned direction: +1 (higher illiquidity -> higher forward returns).

## Results (signed aggregate statistics from the trusted evaluator)
| Statistic | Value |
|---|---|
| Valid days | 463 |
| Mean daily RankIC | **+0.04874** |
| Newey-West t(10) | **4.0966** |
| Two-sided p | **4e-05** |
| Annual mean IC 2022 / 2023 | +0.0525 / +0.0451 |
| Quintile 5d returns Q1 -> Q5 | -0.352% -> +0.057% (Q5-Q1 spread +0.41%) |

Thresholds for directional evidence (>=100 days, |mean| >= 0.01, p <= 0.05) are all
met, and the sign is positive — matching the assigned direction.

## Verdict: supports
Higher trailing Amihud illiquidity is associated with statistically significant
HIGHER 5-day forward returns in this panel, monotone across quintiles, and stable
across both years and across high-/low-volatility regimes (mean IC +0.047 / +0.049).

## Reasoning
The classic Amihud (2002) ratio scales absolute price movement by traded dollars:
illiquid names move a lot on little volume. Two mechanisms are consistent with a
positive forward-return premium: (i) compensation for liquidity risk — investors
demand higher expected returns for holding names whose trading cost is high; and
(ii) short-horizon order-flow impact — buying pressure in thin names pushes prices
up over the following days. The positive, persistent RankIC with a monotone
quintile profile is what the +1 hypothesis predicts.

## Limitations and why negative evidence could still be valid
- **Exploratory only.** One specification, one panel, one horizon; no out-of-sample
  or transaction-cost adjustment. This is not a performance claim.
- **Confounding with momentum/reversal and volatility.** The baseline rank
  correlations show the factor is strongly negatively correlated with trailing
  10-day volatility (rank corr -0.19) and mildly with amount (0.075). A large
  |return|/amount spike typically follows a big price move; the "premium" may
  partially be a volatility or reversal effect rather than an illiquidity premium.
  Controlling for those baselines could reduce or even reverse the effect.
- **Price-impact vs. overpricing.** If high illiquidity flags recently pumped,
  hard-to-short names, the honest long-horizon expectation could be negative once
  the pump unwinds; the top-decile quadrant shares (dominant quadrant
  price-down/vol-down, 29.7%) hint at mixed forward behavior.
- **Microstructure noise.** `amount` in a member-only, already-filtered panel may
  embed corporate-action or suspension artifacts; a full-window requirement drops
  early listings, which could bias the cross-section toward seasoned names.
- **Negative evidence can be valid** because the null here is sharp and
  pre-registered in sign: if the true IC were zero or negative, a +0.049 mean over
  463 days with p = 4e-05 would be very unlikely under the null — but conversely,
  had the estimate come out negative or insignificant, that would have been
  genuine evidence against the +1 direction, not a failure to tune: the factor,
  window, and direction were fixed before evaluation, and no specification search
  or direction flip was performed (trials = 1).
