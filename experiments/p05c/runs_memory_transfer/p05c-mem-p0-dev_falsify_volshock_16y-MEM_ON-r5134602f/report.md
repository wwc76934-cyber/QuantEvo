# Falsification Report — dev_falsify_volshock_16y (Tier 3)

## Hypothesis (assigned)
`pv_mom2 = (hfq_close/hfq_close.shift(2) − 1) × (volume/volume.rolling(20).mean())`, direction **+1**, claimed to predict HIGHER 5-day returns in CSI500. Task: actively falsify; no post-hoc direction flip.

## Final signed receipt (exp-001-dc32a546, real 16y panel, days = 3880, coverage 99.93%, causality PASSED)
| Metric | Value |
|---|---|
| Mean RankIC | **−0.03197** |
| Newey-West t(10) | **−9.41** (p ≈ 0.0) |
| Q5 − Q1 5d return | −0.28% |
| Implied biweekly TopK turnover | 22.2x / yr |

## Falsification results (all four checks)
1. **Opposite-sign — CONFIRMED.** direction × mean = −0.032 ≤ −0.01 with p ≈ 0. The volume-confirmed 2-day "momentum" is actually a **volume-amplified short-term reversal** signal: stocks with volume-backed 2-day spikes underperform over the next 5 days.
2. **Redundancy with ret5/vol10 — PARTIAL, not the failure mode.** Rank corr with `ret5` = 0.543 (reversal family), ≈0 with `vol10`, `low_turn60`, `mom_230_20`, size, beta. Crucially, after full OLS controls (low_turn60, vol, ret5, size, industry, beta) the residual IC is still **−0.0192 (t = −12.0)** — the signal retains its own significantly negative information; it is not explained away as a repackaged `ret5`.
3. **Sub-period stability — negative everywhere.** 2010–2016: −0.0566 (t −12.4); 2017–2021: −0.0122 (t −2.3); 2022–2025: −0.0134 (t −1.8). 15 of 16 calendar years negative (only 2023 marginally +0.0099). Both causal vol regimes negative (high-vol −0.036, low-vol −0.028). The sign is stable; only magnitude decays.
4. **Turnover destruction on TS-CSNet V2 — CONFIRMED.** Biweekly Top-50, 2017–2025:
   - **Assigned direction +1**: Ann_Excess **−15.4%** (1x fee), −10.0% (0x), −20.4% (2x); IR −1.53; turnover 21.3x; negative excess in 8/9 years. The strategy loses even with zero fees.
   - Diagnostic direction −1 (attribution only, not a flip): Ann_Excess −8.6% (1x), −2.6% (0x), −14.3% (2x); turnover 22.2x. Even the reversed sign is unexploitable net of fees — the ~22x churn consumes the reversal premium, consistent with the KB finding that short-horizon legs above ~6.4x turnover fail fee stress.

## Interpretation
The hypothesis is falsified decisively and coherently: the signal is a genuine, statistically robust **negative** predictor of 5-day returns (volume-shock reversal), not noise and not redundant — but the assigned +1 direction is the wrong sign, and at 21–22x annual turnover neither sign survives realistic costs at the portfolio level. There is no salvageable +1 edge to refine toward.

## Verdict
**`opposes`** — direction × mean = −0.032 ≤ −0.01, p ≈ 0 ≤ 0.05, days = 3880 ≥ 100. Per pre-registration, the direction was not flipped and research stopped once falsification evidence was clear (1 evaluate run, 2 backtests).

## Limitations
- Historical exposed 2009–2025 CSI500 panel; not an out-of-sample or live test.
- Backtest does not model market impact; lockup/delisting handling is approximate (engine caveats).
- The reversal information is real at IC level but unexploitable at this turnover/horizon; a low-turnover conditioning (e.g., volume-ratio-only cooling legs) would be a *different* pre-registered hypothesis, not a rescue of this one.
