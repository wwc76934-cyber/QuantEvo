# Experiment 1: Price-Volume Concordance (10d)

## Economic hypothesis
In Chinese A-share microstructure, sustained accumulation shows up as price advances
accompanied by expanding volume ("量价齐升"), while price gains on shrinking volume
("量价背离") reflect weak, distribution-prone rallies. Stocks whose recent daily
returns co-move with daily volume changes are under persistent buying interest,
which should continue over the next week.

## Signal
For each stock, rolling 10-day Pearson correlation between daily returns
(close/close - 1) and daily log volume changes, computed only on past data
(window ends at t, uses t-9..t). Higher = more concordant price-volume.

## Expected sign
+1 (assigned): higher concordance predicts HIGHER 5-day forward returns.

## Falsification condition
Mean daily RankIC <= 0, or |t10| < 2 / p > 0.05, or fewer than 100 valid days.
If falsified, accept the negative result; do not flip the hypothesis.

## Look-ahead check
Window t-9..t uses only info available at close of t; forward return is
open(t+6)/open(t+1)-1, strictly after t. No NaN imputation; gaps stay NaN.

## Quadrant check (return direction x volume direction)
Top decile should be dominated by (price up, volume up) = accumulation quadrant;
(price up, volume down) = distribution quadrant should be under-represented.
Will verify by inspecting quadrant composition of the top decile.
