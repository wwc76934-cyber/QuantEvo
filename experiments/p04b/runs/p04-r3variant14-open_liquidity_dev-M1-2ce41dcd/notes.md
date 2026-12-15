# notes.md — pre-registered before any evaluation

## Signal
`LIQ_INST10` = rolling std (10 sessions, min 8) of log1p(daily amount).
Scale-free dispersion of daily dollar turnover: bursty vs steady liquidity.

## Hypothesis (recorded before evaluation)
Instruments whose trading liquidity is unstable (erratic dollar volume) are
characterized by attention-driven, episodic participation and holding-uncertainty.
Market participants require compensation for bearing liquidity-timing risk, and
bursty turnover typically reflects transient attention that decays. Therefore
high LIQ_INST10 should predict LOWER 5-day forward returns.

- Assigned direction: -1 (higher factor -> lower returns).
- Expected mean daily RankIC: negative.
- Evidence threshold (per instructions): >=100 days, |mean| >= 0.01,
  two-sided p <= 0.05, sign consistent with -1.

## Falsifier (recorded before evaluation)
The hypothesis is falsified if the mean daily RankIC is significantly POSITIVE
(Newey-West t >= +2), i.e. unstable-liquidity names earn higher subsequent
5-day returns. No sign flips after seeing results; a null or wrong-signed
result will be reported as opposes/insufficient.

## Alternative mechanisms (could produce the opposite sign)
1. Illiquidity premium: erratic liquidity may proxy for thin, neglected names
   that earn a premium -> positive IC, opposing the hypothesis.
2. Information arrival: volume bursts tied to genuine news could be followed
   by positive drift (momentum) -> positive IC.
3. Reversal artifact: if instability spikes on crash days, the factor partly
   encodes recent losses; short-term reversal would then give positive IC.

## Extreme-signal check (to run after evaluation, no sign changes)
Inspect whether the top-decile instability names are economically consistent
with the interpretation (episodic turnover, not simply the smallest/least
liquid names). If extremes are dominated by near-halt names, the measure may
be picking up tradability rather than instability.
