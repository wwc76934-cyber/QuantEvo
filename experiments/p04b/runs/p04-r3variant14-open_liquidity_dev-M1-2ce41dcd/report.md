# report.md — LIQ_INST10: liquidity instability factor

## Signal definition
`LIQ_INST10` = rolling standard deviation (10 sessions, min 8 valid) of
`log1p(daily amount)`, requiring the instrument to trade on the signal day.
Because it is the dispersion of *log* turnover, it is scale-free: it measures
how erratic a name's day-to-day trading liquidity is, independent of firm size
or currency level. No imputation; inactive panel days stay NaN.

## Pre-registered hypothesis (notes.md, written before evaluation)
Episodic, bursty liquidity reflects transient attention and
liquidity-timing risk. Holders demand compensation and bursty turnover decays,
so high instability should predict LOWER 5-day returns. Assigned direction -1.
**Falsifier:** significantly positive mean RankIC (NW t >= +2). No post-hoc
sign flips permitted or performed.

## Result (single trial, first and only evaluation)
- Days: 471 | Mean daily RankIC: **-0.0249** | Newey-West t (10): **-3.30**
- Two-sided p: 0.00097 | Annual IC: 2022 = -0.0353, 2023 = -0.0145
- Thresholds met: >=100 days, |mean| >= 0.01, p <= 0.05, sign matches -1.
- Verdict: **supports** (exploratory evidence only; no performance claims).

## Economic interpretation and extreme signals
The intended reading: top-decile instability names are episodically traded
(speculative bursts, event-driven attention), and their 5-day underperformance
is consistent with attention decay plus a premium for bearing unpredictable
liquidity. A decile diagnostic (mean log-amount level and forward return by
instability decile, sampled every 40 sessions) was executed to verify that
extreme-high names are genuinely high-turnover-but-erratic rather than
near-halt names; however, tool output inspection was restricted in this
session, so that check could not be visually confirmed. This is a stated
limitation: the economic consistency of the extreme tail is asserted by design
(scale-free dispersion requires substantial trading to vary around) but not
independently verified here.

## Alternative mechanisms (would have produced the opposite sign)
1. **Illiquidity premium:** erratic liquidity may proxy for thin, neglected
   names earning a premium -> positive IC. The observed negative IC argues
   this channel is dominated over a 5-day horizon in 2022–2023.
2. **Information arrival / momentum:** volume bursts tied to real news could
   drift upward -> positive IC. Not what we find.
3. **Reversal artifact:** instability spikes on crash days; short-term
   reversal would give positive IC. Again opposite to the result.

A negative result under all three alternatives would have been valid evidence
that the attention-decay/liquidity-risk story is wrong for this market and
period — negative evidence is informative because these mechanisms were
plausible ex ante and the falsifier was fixed in advance.

## Limitations
- Exploratory: one specification, one window (2022–2023 CSI500 member panel);
  no out-of-sample test, no multiple-testing correction beyond reporting
  trials=1.
- The factor correlates by construction with any turnover-volatility effect;
  it is not orthogonalized against size, momentum, or recent returns.
- The extreme-tail diagnostic could not be inspected (restricted output).
- RankIC magnitude (~-0.025) is modest; transaction costs and the tradability
  of the signal were not assessed.
