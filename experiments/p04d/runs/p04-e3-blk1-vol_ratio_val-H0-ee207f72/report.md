# Report: Volatility-Expansion Ratio (5d/20d) vs 5-Day Forward Returns

## Factor definition
- Daily log returns from `hfq_close`: `lr = log(close).diff()`.
- `vol5` = population std (`ddof=0`) of `lr` over a trailing 5-session window; `vol20` = same over 20 sessions. Both require full windows (`min_periods = window`).
- Factor = `vol5 / vol20`. Infs (zero 20d std) mapped to NaN; output reindexed to the exact input axes; no imputation.

## Hypothesis (assigned direction: -1)
Short-term volatility expansion relative to medium-term volatility predicts LOWER 5-day forward returns.

## Results (single pre-registered trial, horizon=5, paired daily ranks)
| Metric | Value | Threshold | Pass |
|---|---|---|---|
| Days | 458 | >= 100 | yes |
| Mean daily RankIC | -0.01654 | sign = -1, |mean| >= 0.01 | yes |
| Newey-West t (lag 10) | -1.8771 | — | — |
| Two-sided p | 0.0605 | <= 0.05 | **no** |

Verdict: **insufficient**. The sign matches the assigned direction (-1) and the magnitude clears 0.01, but the two-sided p-value (0.0605) misses the 0.05 cutoff, so directional evidence is not established under the pre-specified rule. Direction was fixed in advance and not flipped after seeing results.

Secondary diagnostics (exploratory, not used for the verdict):
- Annual split: mean IC -0.0304 (2022) vs -0.0035 (2023) — the effect is concentrated in 2022 and nearly absent in 2023, which explains the weak overall t-statistic and suggests instability rather than a robust relationship.
- Volatility regimes: mean IC -0.0265 on high-vol days vs -0.0065 on low-vol days — consistent with the ratio being informative mainly in turbulent markets.
- Quintile spread (Q5-Q1): -0.00168, monotone-ish decline across quintiles, directionally consistent with the hypothesis.
- Baseline rank correlations: 0.24 (vol10), 0.21 (ret5), 0.30 (amount12) — the ratio overlaps substantially with plain short-term reversal and level-of-volume factors, so any incremental content is questionable.

## Why negative (insufficient) evidence may be valid
- The test was pre-registered with fixed thresholds (100 days, |IC| >= 0.01, p <= 0.05) and a fixed direction; failing one criterion is a legitimate outcome, not a setup error. With 458 daily observations, power is adequate: an IC of -0.0165 would typically be detectable, so the borderline p-value reflects a genuinely small and time-unstable effect, not a short sample.
- The year split (strong 2022, flat 2023) is exactly the pattern expected from a fragile, regime-dependent signal; accepting it on the strength of one favorable year would be selection bias.
- The factor is highly correlated with known short-horizon effects (reversal, volume), so a null result is plausible on priors: the volatility-expansion ratio may add little beyond those baselines.
- Conversely, this is exploratory evidence only: a single panel, one horizon, no multiple-testing correction beyond the pre-set rule, and no out-of-sample confirmation. "Insufficient" here means "not demonstrated on this data," not "disproven in all markets or specifications."

## Limitations
- One market (CSI500 members), two years (2022-2023), one horizon (5 days); results may not generalize.
- RankIC with paired daily ranks on a tradable-filtered panel; microstructure/cost effects are not modeled.
- The 0.0605 p-value is close to the threshold; a different lag choice for Newey-West or a one-sided test would flip the conclusion — which is precisely why the rule was fixed ex ante and respected.
