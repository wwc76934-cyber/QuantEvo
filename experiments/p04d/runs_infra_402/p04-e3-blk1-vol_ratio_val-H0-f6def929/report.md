# Report: Volatility Ratio (5d/20d) vs 5-Day Forward Returns

## Factor definition
- `log_ret(t) = ln(hfq_close(t)) - ln(hfq_close(t-1))`, computed per instrument.
- `vol5` = population std (ddof=0) of the trailing 5 log returns; `vol20` = population std (ddof=0) of the trailing 20 log returns.
- Factor = `vol5 / vol20`. A window is used only if it is **full**: the count of non-NaN returns inside the 5-day (resp. 20-day) window equals 5 (resp. 20). No imputation; gaps propagate to NaN. Output is a dates x instruments float frame matching the input axes.

## Hypothesis and assigned direction
Short-term volatility expansion relative to medium-term volatility (ratio > 1) predicts **lower** 5-day forward returns. Assigned direction: **-1** (higher factor → lower forward return, i.e., negative RankIC).

## Results (single pre-registered run, trials = 1)
| Statistic | Value |
|---|---|
| Days (valid cross-sections) | 458 |
| Mean daily RankIC | **-0.01654** |
| Newey-West t (lag 10) | **-1.8771** |
| Two-sided p (normal) | **0.0605** |
| Annual mean IC | 2022: -0.0304, 2023: -0.0035 |
| Coverage | 484 dates x 729 instruments, 98.0% tradable coverage post 65d warm-up |

Decision rule applied: require ≥100 days (pass: 458), |mean| ≥ 0.01 (pass: 0.01654), two-sided p ≤ 0.05 (**fail: 0.0605**). Verdict: **insufficient**.

## Interpretation
- The sign is consistent with the assigned direction and the magnitude clears the 0.01 threshold, but the Newey-West t of -1.88 does not reach conventional significance at the 5% level. Under the pre-stated rule this is **insufficient evidence**, not support.
- The effect is concentrated in 2022 (mean IC -0.0304) and nearly absent in 2023 (-0.0035), which itself suggests instability; the pooled t is dragged by year-2 attenuation.
- Quintile pattern is monotone-ish (Q5 mean 5d return -0.20% vs Q1 -0.04%, spread -0.17%), directionally consistent, but this is descriptive only.
- The factor correlates positively with baselines (vol10: 0.24, ret5: 0.21, amount12: 0.30), so part of any signal overlaps with known short-horizon reversal/liquidity effects; the ratio form isolates *relative* vol expansion but is not orthogonalized here.

## Why negative (non-confirming) evidence may be valid
- The test was pre-registered with a fixed factor, fixed horizon (5 sessions, open(t+6)/open(t+1)-1), fixed direction (-1), and fixed thresholds before any result was seen; there was no specification search, so the p-value is a valid test of the stated hypothesis.
- A p-value of 0.0605 means that if the true IC were exactly zero, a t-statistic this extreme would occur ~6% of the time — not rare enough to clear the pre-committed 5% bar. Accepting it would inflate false-positive rates, especially given only one year (2022) drives the signal.
- Negative evidence here is informative: the vol-expansion effect, if real, is weak, regime-dependent, and not robust enough to act on at this sample size. Failing to confirm is a legitimate outcome of an honest single-trial test.
- Limitations: two years of CSI500 data only; overlapping 5-day horizons handled via NW lag 10 but cross-sectional dependence across dates may still bias t upward or downward; no transaction-cost or turnover analysis (exploratory only, no performance claims); factor not orthogonalized to baseline vol/momentum/liquidity factors.
