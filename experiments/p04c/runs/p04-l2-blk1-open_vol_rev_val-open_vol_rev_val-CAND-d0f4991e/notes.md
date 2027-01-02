# Pre-registration (written before any evaluation run)

## Research question
Does short-term price reversal behave differently under high vs low volatility regimes?

## Hypothesis (pre-registered, directional)
Short-term reversal is stronger for high-volatility names: a stock's past 5-day return,
weighted by its trailing volatility standing within the cross-section, negatively predicts
the next 5-day open-to-open return. Operationalized as a leak-free daily signal

    F(t) = -ret5(t) * (1 + zvol(t))

where ret5(t) = close(t)/close(t-5) - 1 and zvol(t) is the cross-sectional z-score of the
20-day std of daily close returns (clipped to [-3, 3]).

Assigned direction: +1 (higher factor value predicts HIGHER 5-day returns).

## Testable predictions
1. Mean daily RankIC (horizon 5, open(t+6)/open(t+1)-1, paired ranks) >= +0.01 with
   two-sided normal p <= 0.05 over >= 100 days.
2. Stability: sign of mean RankIC consistent across year halves (2022H1, 2022H2, 2023H1, 2023H2).
3. Regime difference: reversal strength is larger on high-volatility days (cross-sectional
   mean vol above its trailing median) than on low-volatility days.
4. Incremental value: vol-weighting (F) should not be worse than plain reversal (-ret5);
   a positive IC gap (F minus plain) supports the regime interaction.

## Leak-free design
Signal at day t uses only close prices up to t (shifts/rolling windows end at t).
Evaluation target starts at open(t+1). No imputation: inactive observations stay NaN and
NaN propagates. No file access inside compute().

## Stopping rule
Stop after at most 3 evaluate.py runs of the pre-registered factor (debug/retries included).
If the directional bar (|mean| >= 0.01, p <= 0.05, >= 100 days) is not met, record the
negative/inconclusive result honestly; no factor redesign after seeing results, no direction flip.
