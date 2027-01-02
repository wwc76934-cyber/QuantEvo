# Experiment 1: Price-Volume Relationship on CSI500 Panel

## Economic Hypothesis
I hypothesize that stocks with **abnormally high volume relative to their recent volume trend** will experience **positive 5-day forward returns**. This is based on the concept that increased trading volume often precedes price momentum, as new information is being incorporated into prices. High volume can signal institutional accumulation or increased investor attention, both of which may drive prices higher in the short term.

## Expected Sign
Higher signal (abnormal volume) predicts HIGHER 5-day forward returns.
Assigned direction: +1 (matches hypothesis)

## Falsification Condition
The hypothesis would be falsified if:
1. The mean daily RankIC is negative (opposite sign from expected)
2. The Newey-West t-statistic is not significant at the 5% level (|t10| < 1.96)
3. The economic narrative doesn't hold when checking four quadrants of the relationship

## Factor Construction
I will compute abnormal volume as:
`abnormal_volume = volume / volume.rolling(20).mean() - 1`

This measures current volume relative to its 20-day moving average, capturing unusual trading activity.

## Look-ahead Prevention
- Using rolling mean ensures no future information leakage
- No full-sample statistics (std, mean) without rolling windows
- Factor will be computed day-by-day using only historical data

## Economic Narrative Check
After computing the factor, I will check if top-decile stocks (highest abnormal volume) indeed show the expected relationship with forward returns across four quadrants:
1. High abnormal volume → High returns (expected)
2. High abnormal volume → Low returns (contrary)
3. Low abnormal volume → High returns (contrary)
4. Low abnormal volume → Low returns (expected inverse)