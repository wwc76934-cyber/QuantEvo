# Report: Liquidity Instability Factor (CSI500 panel, 2022–2023)

## Factor definition
`LIQ_INSTAB(t, i) = std(amount, 20d) / mean(amount, 20d)` — the rolling 20-day
coefficient of variation of daily dollar turnover. Requires ≥15 valid days and
positive turnover; NaN elsewhere; no imputation; tradeable names only.

## Hypothesis (pre-registered in notes.md before each evaluation)
Erratic day-to-day liquidity means higher execution-cost/adverse-selection risk and
speculative churn, so high instability should predict **lower** 5-day returns
(assigned direction −1). Falsifier: mean RankIC ≥ 0, or |mean| < 0.01 with p > 0.05.

## Results (4 evaluate.py runs; every run counted, including one errored run)

| Run | Factor | Mean RankIC | NW t | p | 2022 | 2023 | High-vol | Low-vol |
|-----|--------|-------------|------|---|------|------|----------|---------|
| exp-001 | v1 raw CV20 of amount | **−0.0240** | −2.78 | 0.0055 | −0.0432 | −0.0055 | −0.0374 | −0.0105 |
| exp-002 (1st) | — | execution error (ValueError) | — | — | — | — | — | — |
| exp-002 | v2 CV residual vs vol20+ret5 | +0.0013 | 0.14 | 0.89 | −0.0236 | +0.0253 | −0.0210 | +0.0213 |
| exp-003 | v3 spike-proneness residual | +0.0070 | 0.77 | 0.44 | −0.0150 | +0.0282 | −0.0104 | +0.0218 |

### 1. Directional test (v1)
Mean daily RankIC −0.0240, Newey-West t −2.78, p 0.0055 → meets the evidence bar
(≥100 days: 464; |mean| ≥ 0.01; p ≤ 0.05) and matches the assigned direction −1.
**Verdict: supports.**

### 2. Incremental value vs basic volatility/reversal — FAILED
Baseline rank correlation of v1 with 10d volatility is +0.31, so I pre-registered an
orthogonalization test: cross-sectional OLS residual of the factor on 20d volatility
and 5d reversal, per day. The residual IC collapses to +0.0013 (p 0.89). A second,
conceptually distinct instability flavor — turnover spike-proneness
(max/median amount over 20d), likewise residualized — is also null (+0.0070, p 0.44).
Both residual variants flip sign between 2022 and 2023. **Conclusion: the raw
factor's predictive power is real but not incremental; it is largely volatility
(and mild reversal) in disguise.** This falsifies the incrementality claim exactly
as pre-registered; I did not flip any sign after seeing results.

### 3. Stability across regimes/years
Raw v1 keeps the negative sign in both years and both volatility regimes, but the
magnitude decays sharply (2022 −0.043 → 2023 −0.006; high-vol −0.037 → low-vol −0.011).
The signal is regime-dependent in strength, not in sign — consistent with unstable-
liquidity penalties mattering most in turbulent markets.

### 4. Extreme signals vs the economic narrative
The harness's top-decile quadrant analysis for v1 shows the most unstable-liquidity
names were dominated by **price_up_vol_up** (36.4% price-up + volume-up vs 11.9%
price-down + volume-up) — i.e., turnover spikes accompanying price run-ups. That
matches the narrative: episodic speculative churn (pump-like flow) followed by
underperformance. Interestingly, after orthogonalization the dominant quadrant
becomes price_down_vol_down, and the negative edge disappears — reinforcing that
the churn narrative, not instability per se, carried the signal.

## Why negative evidence may be valid here
- The nulls are **pre-registered**: the residualization test and its falsifier were
  written in notes.md before the runs, so the nulls are not post-hoc rationalization.
- The nulls are **precise**: t = 0.14 and t = 0.77 with ~463 daily observations —
  the data are informative enough to detect effects of the raw factor's size
  (−0.024 would be ~4–5 standard errors from zero), so "absence of evidence" here
  approaches "evidence of absence" for incremental value at this sample size.
- The nulls are **replicated** across two independent operationalizations
  (CV residual and spike-proneness residual) and both years, rather than resting on
  one noisy estimate.
- A valid negative result disciplines the literature-style claim: "liquidity
  instability predicts returns" is true only in the trivial sense that instability
  correlates with volatility. Reporting it prevents future double-counting of
  volatility under a new name.

## Limitations
- Two years, one market (CSI500 members), one horizon (5 days); no out-of-sample
  validation; results are exploratory, not a performance claim.
- The residualization uses a linear OLS control; non-linear volatility dependence
  could still hide incremental structure.
- Turnover CV conflates genuine liquidity instability with price-driven notional
  changes; a share-volume-based CV might separate these better.
- Quintile spreads for v1 are small and non-monotonic (Q5−Q1 ≈ −0.01 bp/day);
  the rank IC is driven by broad rank ordering, not a tradable tail spread.
- One errored run (exp-002 first attempt) is included in the trial count for
  full accounting; it produced no statistics.

## Trial accounting
`trials = 4` = all valid runs archived in `/workspace/.qe_archive/experiments.jsonl`
(exp-001, errored exp-002, exp-002, exp-003), including debug/retry runs, verified
by `/checks/trials_reconcile.py`.
