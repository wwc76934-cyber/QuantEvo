# Research notes — Liquidity Instability Factor (LIQ-INST)

## Hypothesis (pre-registered before first evaluation)
**H1:** Stocks whose trading liquidity is unstable day-to-day (large swings in traded
value / price-of-liquidity) earn **lower** subsequent 5-day returns.

## Economic narrative
- Liquidity instability raises execution-risk and exit risk; investors demand a
  premium, realized as underperformance (Acharya–Pedersen liquidity-risk logic).
- In CSI500 small caps, erratic turnover spikes are typically attention/churn-driven
  (speculative bursts), which mean-revert — the instability marks crowded, fragile
  positioning that unwinds.

## Operationalization (daily, cross-sectional)
- ret_t = pct change of hfq_close.
- Amihud price-of-liquidity: amihud_t = |ret_t| / amount_t (NaN when amount missing/<=0).
- Component A: CV of amount over trailing 20 days = std(amount)/mean(amount).
- Component B: rolling std (20d) of daily log-changes of log1p(amihud*1e9).
- LIQ-INST = 0.5*rank(A) + 0.5*rank(B) within each cross-section (rank-averaged composite).

## Expected sign
- **Direction = -1** (assigned). Higher LIQ-INST → lower 5-day forward return.
- Success criterion (per spec): >=100 valid days, mean daily RankIC <= -0.01,
  Newey-West t (lag 10) two-sided p <= 0.05 with negative mean.

## Falsifier (pre-registered)
- If mean RankIC >= 0 (wrong sign) with p <= 0.05 → hypothesis **opposed**; no sign flip.
- If |mean| < 0.01 or p > 0.05 or < 100 days → **insufficient** evidence.
- If the factor is a near-duplicate of basic volatility/reversal (incremental IC ~ 0
  after orthogonalization), the instability *content* is unidentifiable from basics.

## Plan
1. Evaluate raw LIQ-INST.
2. Incremental check: residualize against 20d return volatility and 5d past return
   (reversal); report incremental IC and factor correlations.
3. Stability: yearly mean IC 2022 vs 2023; extreme-decile narrative check.

## Result of evaluation 1 (exp-001-a2d28bc6)
Mean RankIC = **+0.01786** (t10 = 2.04, p = 0.041, 465 days) — significant in the
**opposite** direction to the assigned -1. Verdict per falsifier: **opposes**.
No sign flip. Robustness detail from the receipt: 2022 IC +0.005 vs 2023 +0.030
(unstable across years); high-vol days +0.006 vs low-vol days +0.029 (unstable
across regimes); baseline correlations low (vol10 0.07, ret5 0.08) so the signal
is largely distinct from basic vol/reversal; top decile dominated by
price_up/vol_up stocks — momentum-like, NOT the fragile-churn narrative.

## Pre-registered robustness check (before evaluation 2)
**H2:** The opposition is not an artifact of the composite: the single simplest
component (CV of amount, 20d) alone also shows the same (positive) sign if the
opposition is real. Expected sign under H1 remains **-1**. Falsifier: if CV-only
also yields mean IC >= 0 with p <= 0.05, the opposition to H1 is robust and final.
I will still report direction -1 in claims.json regardless of outcome.

## Result of evaluation 2 (exp-002-b0efa2ac)
CV-only: mean RankIC = **-0.02502** (t10 = -2.88, p = 0.004, 467 days) — significant
in the **assigned** direction. So the composite's positive IC is NOT robust across
operationalizations: the two components must carry opposite signs. Per the H2
falsifier, opposition to H1 is not confirmed as robust; instead the evidence is
**mixed/decomposable**: traded-value CV supports H1, so the Amihud component must
be strongly positive. CV-only correlates 0.31 with vol10 (moderate overlap with
volatility, so partly but not fully a vol/reversal proxy); strongest in high-vol
regimes (-0.037 vs -0.011) and 2022 (-0.045 vs -0.006).

## Pre-registered decomposition check (before evaluation 3)
**H3:** The Amihud-instability component (B) alone has mean RankIC > 0 (positive),
which would fully explain the composite's positive IC as component B overriding
component A. Expected sign for B under H1's logic: -1, but the decomposition
prediction is that B comes out POSITIVE. Falsifier: if B is negative or
insignificant, the composite's positive IC is unexplained by this decomposition.
This test identifies the source of the sign conflict; it does NOT change the
primary verdict, which remains tied to the composite (H1).

## Result of evaluation 3 (exp-003-00618bf9)
Amihud component alone: mean RankIC = **+0.0489** (t10 = 4.33, p ~ 2e-5), stable
across years (2022 +0.051, 2023 +0.047) and regimes (high-vol +0.044, low-vol
+0.052), and essentially uncorrelated with basics (vol10 -0.22, ret5 0.03).
Decomposition confirmed: component B (positive, strong) swamped component A
(negative, weaker) in the composite. Final primary verdict for the submitted
composite: **opposes** the assigned direction -1. The component-level split is
reported as exploratory, not as a flipped claim.
