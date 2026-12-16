# Falsification Report: Residualized Liquidity Instability vs. 5-Day Returns

## Hypothesis (assigned direction −1)
Liquidity instability — an equal-weight cross-sectional rank composite of **10d log-amount volatility** and **20d amount CV** — carries incremental predictive information for 5-day forward returns **beyond** the standard controls **vol10** (10d return volatility) and **ret5** (5d reversal), such that higher residual instability predicts LOWER 5-day returns.

## Method (leak-free)
- All features use trailing windows only (rolling 10d/20d, min_periods < window, no centered windows, no future data). Forward return is the harness's open(t+6)/open(t+1)−1.
- Composite: `0.5*xrank(10d std of log amount) + 0.5*xrank(20d CV of amount)`.
- Each day, the composite is **residualized cross-sectionally** on z-scored vol10 and ret5 via NaN-aware OLS (per-day lstsq, ≥30 valid names). The signed signal is the raw residual: higher residual instability should map to lower forward returns (expected negative RankIC).
- No imputation; NaN gaps preserved; masked to CSI500 members that are tradable.

## Signed evaluation receipt (exp-002-a03177e0, verified)
| Statistic | Value |
|---|---|
| Days | 464 |
| Mean daily RankIC | **−0.00546** |
| Newey-West t (10 lags) | −0.689 |
| Two-sided p | 0.491 |
| Annual mean IC | 2022: **−0.0242**, 2023: **+0.0126** |
| Vol-regime split | high-vol days: −0.0216 (n=229), low-vol days: +0.0106 (n=229) |
| Baseline rank corr. | vol10: 0.092, ret5: 0.002, amount12: −0.114 |
| Quintile spread Q5−Q1 (5d ret) | +0.00026 (≈ 0) |
| Top-decile quadrant | dominant: price_down_vol_down (39.5%) |

## Verdict: `insufficient`
Pre-registered rule: `supports` requires days≥100, mean≤−0.01, p≤0.05; `opposes` only for significant positive mean; otherwise `insufficient`. Result: |mean| = 0.0055 < 0.01 and p = 0.49 > 0.05 → **insufficient**. The point estimate is negative (same sign as assigned), so `opposes` would be wrong — there is no significant opposite-sign evidence.

## Interpretation
1. **Redundancy is the most honest reading.** The residual is nearly orthogonal to the controls by construction (corr 0.09 with vol10, 0.002 with ret5), yet retains essentially no predictive power (|IC| ≈ 0.005, t < 1). The prior P04-b negative RankIC (~−0.025) for raw liquidity-instability signals appears largely **absorbed by vol10 and ret5**; whatever instability measures add on top is statistically indistinguishable from zero on this panel.
2. **Instability across regimes.** The effect is not stable: 2022 reproduces the prior negative sign (−0.024), 2023 flips positive (+0.013); high-vol days (−0.022) vs low-vol days (+0.011) point in opposite directions. A real incremental signal should not invert sign between adjacent years of the same panel.
3. **Extreme-decile semantics.** The most-unstable decile (Q5/top 10% of the residual) earns a 5-day return essentially identical to the least-unstable (Q5−Q1 ≈ +0.03 bp), and its dominant forward quadrant is *price down + volume down* — i.e., the extreme names do not show the hypothesized underperformance pattern in any usable way.

## Why this negative evidence can be valid
- The test is **confirmatory in structure**: the signal was residualized against the two standard controls before evaluation, the direction was fixed in advance (−1), and the decision thresholds were pre-registered before the run. The null result is therefore a meaningful falsification attempt, not an unpowered afterthought: 464 daily cross-sections (~230k valid cells) give ample power to detect effects of the magnitude previously reported (an IC of −0.025 with t≈−3 would have been clearly detected).
- The 2022 subsample alone *does* reproduce the prior effect (−0.024), which shows the pipeline can see the phenomenon when it exists; its disappearance in 2023 and in the low-vol regime indicates the original finding was regime-dependent rather than a robust incremental signal.
- Honest limits: one panel (CSI500, 2022–2023), one horizon (5d), one composite weighting, and residualization removes any instability variance shared with vol10/ret5 — the claim tested is specifically *incremental* information, which is what the prior result would need to be useful. Exploratory evidence only; no performance claims.

## Limitations
- `trials` reflects valid archived CLI runs (including a trivial −ret5 probe used to validate the harness); the harness auto-syncs this count.
- Alternative composites (e.g., vol-of-amount over other windows) or interactions with the vol regime were not searched; finding a specification that works only in 2022 would be overfitting, not evidence.
