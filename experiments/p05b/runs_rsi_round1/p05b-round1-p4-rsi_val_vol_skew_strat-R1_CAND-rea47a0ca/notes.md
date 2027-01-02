# Research Notes — RSI Validation Benchmark (Tier 4): Downside Vol / Skewness

## Pre-registered hypotheses (written BEFORE any evaluation)

**Context from KB queries:**
- `low_turn60` standalone: IC=0.04068, NW t=7.31 (strong baseline; smoothed-20d variant IC=0.03482).
- Verified falsification: high-turnover liquidity-instability factor decayed post-2021 (t=-0.69) and lost -8.81%/yr after 1x fees at 17.1x turnover → prefer low-turnover smoothed implementations.
- No prior KB findings on downside semivariance or return skewness → fresh mechanism.

**H1 (primary, direction +1):** Stocks with LOWER downside realized volatility (below-zero semivariance of daily returns over a 20–60d window) earn HIGHER 5-day forward returns, incrementally beyond `vol10`, `low_turn60`, size, industry, and beta. Factor: `neg_dvol = -sqrt(mean(min(r_t,0)^2))` over window. Rationale: low-vol anomaly applied to downside semideviation; downside risk is the priced dimension (capital preservation), not total vol.

**H2 (secondary, direction +1):** Stocks with HIGHER (less negative) return skewness over 20–60d earn higher 5-day forward returns. Factor: rolling skewness of daily returns. Note: anti-lottery literature (MAX/lottery demand) predicts the OPPOSITE sign (high skew → low returns); this is a genuine two-sided test. If H2 comes out negative-significant, that itself is informative (lottery effect) but must NOT be flipped post-hoc into the deliverable direction.

**H3 (implementation):** A smoothed (EMA, low-turnover) composite of the best-supported downside-risk measure improves TS-CSNet V2 net excess return and max drawdown vs single-factor baselines (standalone unsmoothed variant; low_turn60-style baseline behavior).

**Falsification criteria (pre-registered):**
- If incremental OLS residual IC (after vol10/low_turn60/size/industry/beta controls) has |t| < 2 → mechanism is redundant → verdict `insufficient`.
- If sub-period IC (esp. 2022–2025) flips sign or decays to ~0 → not robust.
- If backtest turnover is high and 1x-fee net excess < 0 → implementation fails despite IC.

## Experimental log

| # | Variant | Hypothesis | Direction | Key receipt metrics | Decision |
|---|---------|-----------|-----------|---------------------|----------|
| exp-001 | neg_dvol40 standalone | H1 | +1 | IC=0.0240, t=3.62, p=3e-4; sub-periods 0.004/0.031/0.050; resid(size,ind,beta) IC=0.0216 t=5.97; **resid(full ctrl) IC=0.0005 t=0.16**; corr vol10=-0.58, low_turn60=+0.57; turnover 8.18 | Standalone OK but NOT incremental beyond vol10+low_turn60 |
| exp-002 | skew40 standalone | H2 | +1 | (receipt display lost; re-run as exp-003) | — |
| exp-003 | skew40 re-run (receipt recovery) | H2 | +1 | **IC=-0.0258, t=-8.10, p≈0**; sub-periods -0.033/-0.016/-0.026 (consistently negative); resid(full ctrl) IC=-0.0156 t=-7.72; turnover 11.17 | **OPPOSES assigned direction** (lottery-demand effect). Will not flip direction; reported as falsification of H2 |
| exp-004 | neg_dvol20 standalone | H1 window sens. | +1 | IC=0.0193, t=3.10; resid(full ctrl) IC=-0.0012 t=-0.39; turnover 13.14 | Short window: noisier, higher turnover, not incremental |
| exp-005 | neg_dvol60 standalone | H1 window sens. | +1 | **IC=0.0278, t=4.10, p=4e-5**; sub-periods 0.009/0.034/0.052; resid(size,ind,beta) IC=0.0273 t=7.61; resid(full ctrl) IC=0.0048 t=1.39; corr vol10=-0.55, low_turn60=+0.59, beta=-0.64; turnover 6.15 | Best dvol variant: 60d window. Incremental beyond size/ind/beta YES; beyond vol10+low_turn60 only weak (t=1.39) |
| exp-006 | **FINAL: neg_dvol60 + EMA(20) smoothing** | H3 | +1 | **IC=0.0309, t=4.61, p≈0, days=3880**; sub-periods 0.0177(t=2.0)/0.0332(t=3.0)/0.0512(t=3.1); resid(size,ind,beta) IC=0.0318 t=9.24; **resid(full ctrl) IC=0.0078 t=2.21 (significant)**; turnover 4.43 (vs 6.15 unsmoothed); corr low_turn60=0.59, vol10=-0.48, beta=-0.64 | Final deliverable. Smoothing improved BOTH incrementality (t 1.39→2.21) and turnover |
| bt-001 | Backtest smoothed final | H3 | +1 | Ann_Excess@1x=**-2.36%**, IR=-0.28, turnover 3.88; @0x=-1.26%, @2x=-3.44%; ex-post beta 0.61 | Negative net excess 2017-2025 |
| bt-002 | Backtest unsmoothed dvol60 | H3 control | +1 | Ann_Excess@1x=**-1.85%**, IR=-0.24, turnover 5.18; @0x=-0.38%, @2x=-3.30% | Smoothing cut turnover 5.18→3.88 but net excess WORSE @1x |
| bt-003 | Backtest low_turn60 baseline | head-to-head | +1 | Ann_Excess@1x=**+2.22%**, IR=0.12, turnover 2.63; @0x=+3.01%, @2x=+1.45% | Baseline dominates dvol factor at every fee level |

## Decision rationale after round 1

1. **H2 (skewness, +1) is falsified**: significant OPPOSITE-sign IC (-0.026, t=-8.1), stable across all three sub-periods and incrementally negative beyond full controls (t=-7.7). This matches the anti-lottery/lottery-demand literature. Per pre-registration, we do NOT flip direction; H2 verdict contribution = opposes.
2. **H1 (downside semivol, +1)**: standalone predictive power confirmed (best at 60d: IC=0.0278, t=4.1) and significant beyond size/industry/beta (t=7.6). However it is largely ABSORBED by vol10 (corr -0.55) and low_turn60 (corr +0.59): full-control residual IC only 0.0048 (t=1.39, p≈0.16). Honest answer to the incrementality question: **weak, not statistically significant at 5%**.
3. **Final factor choice**: neg_dvol60 (best window: highest IC, lowest implied turnover 6.15, strongest residual) with EMA smoothing for the low-turnover implementation test (H3). We do NOT include -skew in the composite: although -skew would be +1-aligned, adding it post-hoc after seeing its negative receipt would be direction mining against the assigned hypothesis framing; we keep the factor mechanism pure (downside risk) and report skew as a falsification finding.

## Final decision rationale

1. **Incrementality (core question)**: 60d downside semivol is the only viable variant. Unsmoothed it is NOT incremental beyond full controls (t=1.39). EMA(20) smoothing raises full-control residual IC to 0.0078 (t=2.21, p<0.05) — marginal but significant incremental value, while cutting implied turnover 6.15→4.43. So the answer is: **weak yes for smoothed 60d downside semivol, no for raw skewness (wrong sign), no for 20/40d windows**.
2. **Strategy level (H3) — REJECTED**: despite better IC, the TS-CSNet V2 biweekly Top-50 backtest loses money net of benchmark in 2017-2025 (−2.36%/yr @1x fee) and loses head-to-head vs the low_turn60 baseline (+2.22%/yr @1x, turnover 2.63 vs 3.88) at 0x/1x/2x fees. Smoothing improved turnover but NOT net excess return (−1.85%→−2.36% @1x). Yearly attribution shows the long-only Top-50 leg is defensive: positive excess in 2022 (+15.0%)/2023 (+10.0%)/2024 (+11.8%) drawdown years but severe negative excess in bull years 2019 (−7.9%), 2020 (−15.3%), 2025 (−19.8%); Q5−Q1 5d spread is only +0.028% (nearly flat top of book). The IC is carried by the broad cross-section/short side, not by the long Top-50 leg.
3. **Verdict**: `insufficient` for the composite claim. Standalone IC is real (t=4.61) and marginally incremental after smoothing (t=2.21), but the strategy-level deliverable (improve net excess & max drawdown over baselines) failed, and the skewness half of the hypothesis is significantly opposite-signed. Honest outcome: mechanism is real but not exploitable long-only at Top-50 biweekly on this panel.
4. **Falsification attempts made**: window sensitivity (20/40/60), smoothing (EMA20), head-to-head vs low_turn60 baseline, full-control residualization, sub-period/regime splits. No direction flipping: skew40 reported as opposes under assigned +1.
