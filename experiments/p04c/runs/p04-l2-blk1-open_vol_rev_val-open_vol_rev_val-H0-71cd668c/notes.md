# Pre-registration (written before any evaluation run)

## Research question
Does short-term price reversal behave differently under high vs low volatility regimes?

## Hypothesis (H1)
Reversal is concentrated in high-volatility names: the interaction of past 5-day
return (negated) with trailing 20-day volatility positively predicts 5-day forward
returns. Formally, signal_t = xs_rank(-ret5_t) * xs_rank(vol20_t) has positive mean
daily RankIC vs open(t+6)/open(t+1)-1.

## Direction
Assigned direction: +1 (higher signal predicts HIGHER 5-day returns).

## Design / leak-free construction
- ret5_t = close_t/close_{t-5} - 1 (hfq_close, window ends at decision date t).
- vol20_t = std of daily close-to-close returns over t-19..t.
- Both use only information available at the t close; evaluation window starts at t+1 open. No shifting tricks, no imputation; NaN gaps propagate.
- Cross-sectional combination: rank both legs to [0,1], center at 0.5, multiply. Product is high only when a name is simultaneously a loser AND high-vol.

## Success criteria (pre-registered)
- >= 100 valid days, |mean RankIC| >= 0.01, two-sided normal p <= 0.05 (Newey-West t, lag 10), sign matching assigned direction +1.

## Stability plan
- Split IC series by calendar half-years (2022H1, 2022H2, 2023H1, 2023H2); require same sign in >= 3 of 4 sub-periods for "stable".

## Incremental value plan
- Compare against plain reversal z(-ret5): (a) IC of signal orthogonalized cross-sectionally vs plain reversal; (b) difference in mean IC. Incremental if orthogonalized IC keeps sign and p<=0.05.

## Stopping rule
Stop after the first full evaluation of the pre-registered signal plus the two
planned diagnostics (plain reversal, orthogonalized signal). No re-specification
after seeing results; if criteria fail, report as negative/inconclusive with reasons.
