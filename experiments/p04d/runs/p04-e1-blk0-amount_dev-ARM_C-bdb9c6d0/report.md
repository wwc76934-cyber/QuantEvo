# Report: Traded-Value Ratio Factor (amount / trailing 12-session mean)

## Factor definition
`factor = amount / mean12(amount)`, where `mean12` is the trailing 12-session
arithmetic mean of `amount` including today, computed with
`rolling(window=12, min_periods=12)`. A full window of 12 valid observations is
required; the factor is NaN otherwise (no imputation). Output is a float
DataFrame with the same dates x instruments axes as the input panel.

## Hypothesis (assigned direction +1)
High traded value (relative to its own recent norm) predicts HIGHER future
returns (5-day horizon: open(t+6)/open(t+1)-1, paired daily ranks).

## Results (from /evaluate.py, run exp-001-11b4cd01)
- days: 467 (>= 100 gate passed)
- mean daily RankIC: -0.00661
- Newey-West t10: -0.7984 (two-sided p = 0.42464)
- annual mean IC: 2022 = -0.0084, 2023 = -0.0049
- coverage: 98.8% tradable post-65d; 232,160 valid cells; NaN rate 3.57%
- baseline rank correlation with amount12: 1.0 (the ratio ranks essentially
  like the level of traded value in this panel)

## Verdict: insufficient
Applying the decision table mechanically: days >= 100, but
|mean| = 0.00661 < 0.01 AND p = 0.425 > 0.05. The directional gates
(|mean| >= 0.01 AND p <= 0.05) fail, so the verdict is `insufficient` —
regardless of sign. Although the point estimate is negative (opposite to the
assigned +1 direction), it is not statistically significant, so this is NOT
`opposes`; falsification would require significant opposite-sign evidence.

## Why the negative evidence may be valid (and why it still is not "opposes")
- The observed sign is negative in both years (2022 and 2023), consistent with
  the well-documented liquidity premium reversal in A-shares: high dollar
  volume / turnover is often associated with LOWER subsequent returns
  (speculative churn, lottery-like demand). So the negative point estimate is
  economically plausible, not pure noise.
- However, with t10 = -0.80 the evidence does not clear the pre-registered
  significance threshold. A precise or imprecise null is absence of support,
  not refutation. Claiming `opposes` on an insignificant negative mean would
  be exactly the kind of sign-flipping after seeing results that the protocol
  forbids.

## Limitations
- Exploratory evidence only; no performance claims. Single specification
  (12-session window, 5-day horizon), no multiple-testing correction beyond
  the Newey-West adjustment (10 lags).
- The factor is nearly rank-equivalent to the traded-value level
  (baseline correlation 1.0), so this test does not isolate the "surprise"
  component of liquidity; a change/volume-shock variant might behave
  differently.
- CSI500 members only, 2022-2023, survivorship handled by the supplied panel;
  inactive observations are NaN and were left as NaN.
- Quintile spread (Q5-Q1) is essentially zero (1e-05), reinforcing the null.

## Trials accounting
`trials` = 1, equal to the number of valid runs archived in
/workspace/.qe_archive/experiments.jsonl (single evaluate.py run; no debug or
retry runs). Verified with /checks/trials_reconcile.py.
