# Report: Traded-value spike factor (amount / trailing 12-session mean)

## Factor definition
- `ratio_t = amount_t / mean(amount_{t-11}, ..., amount_t)` (arithmetic mean, window includes today).
- Rolling window of 12 sessions with `min_periods=12`: the value is NaN unless all 12 observations in the window are valid. No imputation; inactive observations stay NaN and simply prevent a ratio until 12 valid sessions accumulate.
- Output is a float DataFrame with exactly the panel's dates x instruments axes.

## Hypothesis (assigned direction: +1)
High traded value relative to its recent norm predicts HIGHER future returns (5-day horizon, open(t+6)/open(t+1)-1, paired daily ranks).

## Results (CSI500 member-only panel, 2022-2023, 467 evaluated days)
| metric | value |
|---|---|
| days | 467 |
| mean daily RankIC | -0.00661 |
| Newey-West t (10 lags) | -0.798 |
| two-sided p | 0.425 |
| annual mean IC 2022 / 2023 | -0.00838 / -0.00488 |

## Verdict: insufficient
The pre-registered thresholds for directional evidence were 100+ days (met: 467), |mean| >= 0.01 (failed: 0.0066), and two-sided normal p <= 0.05 (failed: 0.425). The point estimate is also opposite in sign to the assigned direction, but its magnitude is far below the threshold and statistically indistinguishable from zero, so this is not evidence for the opposite direction either. Per protocol the assigned direction was not flipped after seeing results.

## Why negative evidence may be valid here
- The test is well-powered on its own terms: 467 daily RankIC observations with Newey-West standard errors that account for autocorrelation in the IC series. A true effect of the pre-registered size (|IC| >= 0.01) would very likely have produced |t| well above 0.80; the observed t is consistent with pure noise.
- The factor is mechanically simple and fully determined by the data (no parameters tuned, one trial, no specification search), so there is little room for the null result to be an artifact of overfitting or multiple testing.
- A null or negative result is informative: it says that, in this panel and horizon, a one-session traded-value spike relative to its 12-session norm does not carry a reliable positive (or negative) linear rank signal for 5-day forward returns. Turnover-spike effects, where they exist in the literature, tend to be short-horizon (1-5 days) and often reverse-sign (high turnover -> lower future returns), which is directionally consistent with the small negative point estimate observed here, but the evidence is too weak to claim even that.

## Limitations
- Exploratory evidence only; no performance claims are made and nothing here estimates tradable returns, costs, or capacity.
- Single specification: 12-session window, amount (not volume), 5-day horizon, CSI500 members only, 2022-2023. Other windows, horizons, or universes were not tested, so the verdict does not generalize beyond this setup.
- The rank IC treats cross-sectional ranks of the ratio; extreme ratio outliers (e.g., a session with near-zero trailing mean) could distort ranks, though winsorization was deliberately avoided to keep the factor as specified.
- Newey-West with 10 lags is an approximation; if the true autocorrelation structure differs, the standard error could be somewhat misstated, but not by an order of magnitude.
