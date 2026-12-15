# Experiment 1: Price-Volume Relationship

## Economic Hypothesis
Stocks with high trading volume relative to their recent average volume, combined with positive price momentum, may indicate informed trading and continuation of trends. Specifically, we hypothesize that stocks experiencing both high volume (relative to their own history) and positive recent returns will outperform in the short term.

## Expected Sign
Higher signal predicts HIGHER 5-day forward returns (direction = +1 as assigned)

## Signal Construction
1. Volume z-score: Daily volume standardized against its 20-day moving average and standard deviation
2. Price momentum: 5-day price return
3. Interaction: Multiply volume z-score by price momentum

## Falsification Condition
If the mean RankIC is not significantly positive (|mean| < 0.01 or p > 0.05), or if the sign contradicts our hypothesis (negative mean), the hypothesis is falsified.

## Look-ahead Prevention
- Use only data available at time t (no future data)
- Volume z-score uses rolling window up to t-1
- Price momentum uses close prices up to t
- No forward-looking adjustments

## Economic Narrative Check
We expect top-decile stocks (high signal) to have both:
- High recent volume (relative to their own history)
- Positive price momentum
This should represent stocks with strong buying interest and positive trend continuation.

## Results Analysis
Result: Mean RankIC = -0.0215, t10 = -3.52, p = 0.00043

The negative result contradicts our hypothesis. Analysis shows:
- Top decile: high volume z-score (1.25) but low momentum (0.0092)
- Bottom decile: negative volume z-score (-0.68) but higher momentum (0.0220)
- The interaction seems dominated by volume z-score
- High volume stocks underperform regardless of momentum direction

This suggests our initial hypothesis is falsified. High volume relative to history may indicate distribution or profit-taking rather than informed buying.