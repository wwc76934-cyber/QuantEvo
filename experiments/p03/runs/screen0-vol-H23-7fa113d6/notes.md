# Factor Evaluation Notes

## Hypothesis
Higher trailing 10-session volatility predicts LOWER forward returns.

## Assigned Direction: -1
This means we expect a negative relationship: higher volatility → lower future returns.

## Predicted Sign
Given the assigned direction of -1, I predict that the mean RankIC will be negative. This would mean that stocks with higher trailing volatility tend to have lower forward returns (when ranked daily).

## Observation that would falsify the hypothesis:
If the mean RankIC is positive and statistically significant, this would falsify the hypothesis. Specifically, if we find that stocks with higher trailing volatility actually have higher forward returns (positive RankIC), this would contradict the hypothesis that higher volatility predicts lower returns.

## Factor Implementation Plan:
1. Calculate log returns: log(hfq_close_t / hfq_close_{t-1})
2. For each instrument, compute rolling 10-session volatility:
   - Use 10 one-session log returns
   - Compute population standard deviation (ddof=0)
   - Annualize by multiplying by sqrt(252)
3. Require full window (no partial windows)
4. Return DataFrame with dates × instruments, NaN for gaps