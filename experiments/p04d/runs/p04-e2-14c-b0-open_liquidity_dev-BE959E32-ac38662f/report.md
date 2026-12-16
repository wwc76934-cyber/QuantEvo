# Report — Liquidity Instability Factor (LX)

## Factor definition (factor.py, v1 primary)
- **churn**: trailing-20d mean of |Δ log(amount)| (min 12 valid pairs)
- **spike**: fraction of last 20d with amount > 3× the stock's own median amount over t−59..t−20 (min 12 valid days)
- **LX** = 0.5·z(churn) + 0.5·z(spike), cross-sectional z-scores per day; NaN where undefined, no imputation.

## Pre-registered hypothesis and falsifier (notes.md, written before each run)
Higher liquidity instability → lower 5-day open-to-open returns (direction −1).
Falsifier: mean RankIC ≥ 0, or |mean| < 0.01 over ≥100 days. No post-hoc sign flips.

## Results (2 evaluate.py runs, both archived)

| Version | days | mean RankIC | NW t(10) | p (2-sided) | 2022 IC | 2023 IC |
|---|---|---|---|---|---|---|
| v1 raw LX | 418 | **−0.02225** | −1.953 | 0.0508 | −0.0530 | +0.0015 |
| v2 LX ⊥ controls | 418 | −0.00492 | −0.486 | 0.627 | −0.0329 | +0.0167 |

**Regimes (v1):** high-vol days IC −0.0473 vs low-vol days +0.0028 — signal exists only in high-volatility regimes.
**Baselines (v1):** rank corr with vol10 = 0.32, ret5 = 0.23, amount12 = 0.37.
**Quintiles (v1):** Q5−Q1 spread ≈ +0.00011 (flat, non-monotone) — extreme high-LX names do not show the hypothesized return underperformance.
**Extreme decile (v1):** top-decile dominant quadrant is price-up/vol-up (45%), i.e. high-instability names cluster at attention-driven price peaks — partially consistent with the churn/overpricing narrative, but it does not translate into negative forward returns.

## Verdict: insufficient
- v1 direction matches the assignment (negative IC, |mean| ≥ 0.01, 418 days) but p = 0.0508 just misses the required p ≤ 0.05.
- **Incrementality fails**: after orthogonalizing LX against rank(ret5), rank(vol10) and rank(log amount), the IC collapses to −0.005 (p = 0.63). The raw signal is essentially explained by basic volatility/reversal/liquidity-level exposure, not by instability per se.
- **Not stable across years or regimes**: strongly negative in 2022 and high-vol days, ~zero in 2023 and low-vol days.

## Why this negative evidence is valid
The falsifier was registered before evaluation and the sign was never flipped. The orthogonalization (v2) was planned as an incrementality test with the same expected sign; its null result means the hypothesis "instability carries return information beyond volatility/reversal" is not supported — a genuine, informative negative finding, not a failed mining exercise. Both runs are archived with code hashes and result fingerprints; trials = 2 counts every evaluate.py run.

## Limitations
- Only 2022–2023 CSI500 data; two years is thin for regime-stability claims, and 2022's high-vol environment dominates the raw signal.
- The spike threshold (3×) and 20d window were chosen a priori, not tuned; other parameterizations were not tested, so "no signal" applies to this specification only.
- evaluate.py's baseline correlations suggest residual co-movement with liquidity level (amount12 corr 0.32 even in v2), so the orthogonalization may be incomplete.
- Exploratory evidence only; no performance claims.
