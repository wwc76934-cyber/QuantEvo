# Research notes — liquidity instability factor (pre-registered)

## Hypothesis (written BEFORE any evaluation)
Stocks whose daily trading liquidity (amount) is unstable over the past month —
high coefficient of variation of daily amount — tend to attract speculative,
inattentive flow and face episodic liquidity withdrawal. Such states should
command a risk/attention premium that is paid OUT over the next week, so high
liquidity-instability predicts LOWER 5-day forward returns.

- Expected sign of daily RankIC(factor, fwd 5d open-to-open return): NEGATIVE (direction = -1, as assigned).
- Falsifier: if the mean daily RankIC is significantly POSITIVE (|mean|>=0.01,
  p<=0.05, days>=100) the instability-risk story is wrong and the hypothesis is
  falsified; if the IC is a precise null (|mean|<0.01 or p>0.05) the hypothesis
  is unsupported (insufficient), not flipped.

## Factor definition (factor.py)
liq_cv_t = rolling_std(amount, 20d, min_periods=10) / rolling_mean(amount, 20d, min_periods=10)

Incrementalization: each day, cross-sectionally regress liq_cv on
(basic volatility: 20d std of daily returns) and (reversal: past 5-day return),
keep the residual. The traded signal is the residual, so any measured IC is
incremental to volatility and reversal by construction.

Mask: require tradable & in_csi500 membership; NaN where inputs are NaN. No imputation.

## Regime/robustness plan (after first evaluation)
- Year-by-year mean IC (2022 vs 2023), high/low market-vol halves.
- Inspect top/bottom decile buckets for economic narrative consistency.

## Trial log
(call 1-2) wrote notes.md + factor.py; first evaluate.py run pending.
