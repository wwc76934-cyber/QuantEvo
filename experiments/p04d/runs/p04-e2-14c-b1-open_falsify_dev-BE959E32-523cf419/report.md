# Falsification Report: Incremental Value of Liquidity Instability beyond vol10 and ret5

## Hypothesis under test

Prior P04-b experiments reported negative RankIC (~ -0.025, t ~ -3.0) for raw
10d log-amount volatility and 20d amount CV (higher liquidity instability ->
lower 5-day returns). The open question: is that effect **incremental**
information, or is it redundant with standard momentum/volatility controls?

- **Assigned direction:** -1 (higher signal predicts LOWER 5-day returns)
- **Signal:** cross-sectional OLS residual of 10d std(log amount) regressed on
  [1, vol10 (10d return std), ret5 (5d price reversal)] each day, estimated
  only over member stocks with all inputs present (no imputation; NaN gaps
  preserved). Residual > 0 = instability unusually high given the stock's
  volatility/reversal profile.

## Result (1 evaluate.py run, exp-001-9f83a156)

| Statistic | Value |
|---|---|
| Mean daily RankIC | **+0.00263** |
| Newey-West t (10 lags) | 0.3354 |
| Two-sided p | 0.737 |
| Days / coverage | 468 valid days, 98.9% post-65d coverage, 232,892 cells |
| 2022 vs 2023 annual mean IC | -0.0097 vs +0.0147 (sign flip) |
| High-vol vs low-vol regime mean IC | -0.0099 vs +0.0160 (sign flip) |
| Q5–Q1 5d return spread | +0.00053 (wrong sign for direction -1, negligible) |

## Verdict: `insufficient` (falsification of incremental value)

Per the decision rule (|mean| < 0.01 or p > 0.05 → `insufficient`), the
residualized signal has **no statistically detectable incremental predictive
power**. The mean is +0.0026 — not only insignificant but the *opposite* sign
of the prior claim, though far from significant, so `opposes` is not warranted
(it is reserved for significant opposite-sign evidence).

### Interpretation

1. **Redundancy, not absence of raw signal.** The baseline rank correlations
   show the residual is nearly orthogonal to vol10 (0.0073) and ret5
   (-0.0644) by construction, yet its IC collapses from ~ -0.025 (raw) to
   ~ +0.003 (residualized). This implies essentially **all** of the raw
   liquidity-instability effect was spanned by vol10 and ret5 — most plausibly
   the raw amount-volatility metric proxies for return volatility and recent
   reversal rather than carrying distinct liquidity information.
2. **Regime instability.** Even the point estimate flips sign across volatility
   regimes (-0.0099 high-vol vs +0.0160 low-vol) and across years, consistent
   with noise around zero rather than a small stable effect.
3. **Extreme-decile semantics.** The signed receipt's top-decile quadrant
   analysis shows the dominant quadrant is price_down_vol_down (36.2%), with
   price_up_vol_up at 34.9% — no coherent instability-return pattern in the
   tail, and the Q5–Q1 spread (+0.00053) contradicts the hypothesized
   direction at negligible magnitude.

## Why negative evidence may be valid here

- The test is **constructive**: rather than discarding the prior finding, we
  built the exact object it implies (instability orthogonalized to the
  controls) and showed it carries no signal. A true incremental effect should
  survive orthogonalization; this one does not.
- Power is adequate: 468 daily cross-sections, ~233k cells, 98.9% coverage.
  The Newey-West standard error is tight enough that a true incremental IC of
  the previously reported magnitude (~ -0.025) would have been easily
  detected; the 95% CI on the residual IC is roughly [-0.013, +0.018],
  excluding the prior effect size.
- The residualization is leak-free (rolling windows use only data up to t;
  cross-sectional regression at t uses same-day control values known at the
  close; forward return in evaluation uses open(t+1)→open(t+6)).

## Limitations

- Single specification: 10d log-amount volatility as the instability measure
  (the 20d amount CV variant was not separately residualized; given both had
  similar raw ICs and both are highly correlated with vol10, redundancy likely
  extends, but this is not directly verified here).
- Controls limited to vol10 and ret5; residualization against additional
  controls (e.g., log amount level, which correlates -0.0699 with the signal)
  could shift the estimate, though the current residual is already
  insignificant with wide margin.
- CSI500 member panel 2022–2023 only; regime stability outside this window is
  untested.
- Exploratory evidence only — no performance claims.
