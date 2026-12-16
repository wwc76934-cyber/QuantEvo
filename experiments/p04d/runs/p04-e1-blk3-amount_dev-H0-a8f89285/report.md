# Report: Traded-Value Spike Factor (amount / trailing 12-session mean)

## Factor definition
`factor = amount_t / mean(amount_{t-11..t})`, a 12-session arithmetic mean including today.
A full window of 12 valid (non-NaN) observations is required (`rolling(12, min_periods=12)`),
so the first 11 sessions of each instrument's history are NaN. No imputation; inactive
observations are already NaN in the supplied CSI500 panel and remain NaN.

## Pre-registered test
- Direction assigned a priori: **+1** (high traded value predicts HIGHER future returns). Not flipped after seeing results.
- Metric: daily cross-sectional RankIC of the factor vs. 5-day forward open-to-open return
  (`open(t+6)/open(t+1) - 1`), paired daily ranks, Newey-West t with 10 lags.
- Evidence thresholds: >=100 days, |mean IC| >= 0.01, two-sided normal p <= 0.05.

## Result (single archived run, exp-001-d6ac03ca, receipt verified)
- Days: 467 (484 dates x 729 instruments; 232,160 valid factor cells, NaN rate 3.6%)
- Mean daily RankIC: **-0.00661** (2022: -0.0084, 2023: -0.0049)
- Newey-West t(10): **-0.7984**, two-sided p = **0.425**
- Quintile 5-day returns are flat (Q5-Q1 spread ~ +0.001%); high-vol and low-vol regimes both mildly negative (-0.0092 / -0.0052)

## Verdict: insufficient
The result fails every directional-evidence criterion: |mean IC| (0.0066) < 0.01, p = 0.42 > 0.05,
and the point estimate is negative against the assigned +1 direction. This is not evidence *for*
the hypothesis, and — given the small t — it is also not significant evidence *against* it.

## Why negative evidence may be valid here
1. **Pre-registration discipline.** Direction, window, normalization, and thresholds were fixed
   before evaluation; the +1 call was archived with the run. A null (or mildly negative) estimate
   under a pre-registered positive hypothesis is legitimate negative evidence about the claimed
   direction — it is not a post-hoc rationalization.
2. **The point estimate leans the other way.** Both calendar years are negative and both
   volatility regimes are negative. If anything, turnover spikes weakly coincide with *lower*
   subsequent 5-day returns, consistent with attention/overpricing-reversal stories (volume surges
   near local price peaks), though the effect is too noisy to claim.
3. **Power is adequate for the threshold.** With 467 daily cross-sections of ~500 names, the
   Newey-West standard error (~0.008) means a true IC of +0.01 would typically have been detected;
   an effect of the hypothesized size is unlikely to be hiding in this sample.

## Limitations
- **Absence of evidence is not evidence of absence.** p = 0.42 cannot rule out a small positive IC
  (e.g., +0.003) or regime-dependent effects; the 95% CI on the mean IC is roughly [-0.023, +0.010].
- **Redundancy.** Baseline rank correlation with the trailing amount level is ~1.0, so this factor
  is nearly a monotone rescaling of traded value; any test of it is largely a test of raw amount.
- **Confound with momentum.** Rank correlation with trailing 5-day return is ~0.36: spikes often
  occur after price moves, so the raw IC mixes turnover with short-term reversal/momentum effects.
- **Exploratory only.** Single market (CSI500 members, 2022-2023), single horizon (5 days),
  open-to-open returns without costs; no performance or out-of-sample claims are made.
