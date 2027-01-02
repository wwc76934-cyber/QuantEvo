# Experiment 1: Volume-Price Interaction Factor

## Economic Hypothesis
Stocks exhibiting both positive price momentum and above-average trading volume represent informed buying pressure that is likely to persist. When volume confirms price direction (high volume on up days), it suggests stronger conviction behind the price move, leading to continued outperformance.

## Expected Sign
Higher signal predicts HIGHER 5-day forward returns (direction = +1)

## Falsification Condition
If the mean RankIC is negative or statistically insignificant (|t10| < 1.96 corresponding to p > 0.05), the hypothesis is not supported.

## Factor Construction
Signal = sign(price_return) * volume_zscore
Where:
- price_return = hfq_close(t) / hfq_close(t-1) - 1
- volume_zscore = (volume(t) - mean(volume over past 20 days)) / std(volume over past 20 days)
- Only include stocks that are tradable (tradable=1)

## Look-ahead Prevention
- Using only data up to time t for both price_return and volume_zscore
- Rolling window statistics computed with expanding window up to t-1
- No future information included

## Economic Narrative Check
Top decile should contain stocks with both positive returns and high volume (quadrant: high volume, positive return). We'll verify this after computing the factor.