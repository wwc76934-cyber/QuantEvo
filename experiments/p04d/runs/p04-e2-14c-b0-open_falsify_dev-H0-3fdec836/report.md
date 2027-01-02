# Falsification report: does liquidity instability add incremental information beyond vol10 and ret5?

## Claim under test (assigned direction −1)

Higher liquidity instability — composite of 10d log-amount volatility and 20d amount CV —
predicts **lower** 5-day returns **incrementally** beyond standard controls (10d return
volatility `vol10`, 5d reversal `ret5`).

## Method (leak-free)

`factor.py#compute` builds, from the raw panels only:

- `liq_raw = 0.5·z(roll10 std of log amount) + 0.5·z(roll20 CV of amount)` (cross-sectional z each day)
- controls: `vol10 = roll10 std of daily returns`, `ret5 = close_t/close_{t−5} − 1`
- per-day cross-sectional OLS residual of `liq_raw` on `[1, vol10, ret5]` (uses only information
  available at decision time t; no future data, no imputation), then cross-sectional z of the residual
- masked to `tradable & in_csi500`; NaN preserved for gaps

Evaluation: `qe.evaluate(..., horizon=5)` — forward return `open(t+6)/open(t+1) − 1`, paired daily
ranks; significance via Newey–West t (lag 10).

## Results (signed receipts)

| run | signal | days | mean RankIC | t10 | p | 2022 / 2023 IC | high-vol / low-vol IC |
|---|---|---|---|---|---|---|---|
| exp-003 (ablation) | RAW instability | 467 | **−0.0269** | −3.16 | 0.0016 | −0.0442 / −0.0101 | −0.0371 / −0.0138 |
| exp-001 (claim) | RESIDUAL vs vol10+ret5 | 467 | **+0.0003** | +0.04 | 0.967 | −0.0207 / +0.0209 | −0.0171 / +0.0184 |

(A second archived run, exp-002, was an accidental duplicate of exp-001 — an env-var switch did not
reach the sandboxed `compute`; hence trials = 3 runs, 2 distinct signals.)

**Baseline collinearity (from receipts):** RAW instability vs vol10 rank corr **+0.41**, vs ret5
+0.11. The instability composite is substantially entangled with simple return volatility.

## Verdict: `insufficient` — the effect is redundant, not incremental

1. **Raw effect replicates.** The uncontrolled composite gives mean RankIC −0.0269, t = −3.16 —
   matching the prior P04-b report (≈ −0.025, t ≈ −3.0). The prior finding is real in this panel.
2. **But it is fully absorbed by the controls.** After orthogonalizing on vol10 and ret5, the IC is
   +0.0003 (|mean| ≪ 0.01, p = 0.97). Essentially **zero incremental rank information**. Given the
   +0.41 rank correlation with vol10, the raw signal largely *is* a noisy volatility signal.
3. **Unstable residual.** The residual IC flips sign by year (−0.021 in 2022, +0.021 in 2023) and by
   volatility regime (−0.017 high-vol days, +0.018 low-vol days) — no stable directional core.
4. **Extreme-decile semantics do not support the story.** For the residual signal, the top decile
   (highest excess instability) has Q5−Q1 spread **+0.00014** (≈ 0, wrong sign for direction −1);
   quintile means are non-monotonic (Q1 lowest at −0.00172). Its top-decile dominant quadrant is
   "price_down_vol_down" (38%), but with no return penalty. (For the raw signal the top decile is
   dominated by "price_up_vol_up" at 42% — high instability names were actively rising names — yet
   they still underperformed forward, consistent with a volatility/reversal-driven effect.)

## Why this negative evidence is valid

- The raw signal **does** show the predicted significant negative IC in the same panel, same horizon,
  same pipeline — so the null is not an artifact of a broken pipeline or wrong horizon.
- The residual signal retains full cross-sectional dispersion (q05…q95 ≈ −1.30…+1.76, 232k valid
  cells, 98.9% tradable coverage) — the null is not caused by a degenerate/collapsed signal.
- The test is exactly the incrementality question: if instability mattered *beyond* vol10 and ret5,
  its orthogonalized component would still predict. It does not (p = 0.97).

## Limitations

- Single market (CSI500), single window (2022–2023, 467 evaluated days); the raw effect itself
  weakens from 2022 (−0.044) to 2023 (−0.010), so even the uncontrolled effect is regime-dependent.
- Residualization is linear and rank-based distortion is possible; a nonlinear interaction
  (e.g., instability mattering only conditional on high vol10) is not ruled out — but the
  high-vol/low-vol regime split of the residual shows sign instability, not a hidden regime effect.
- Composite weighting (0.5/0.5) is unoptimized by design; optimizing it would invite overfitting.
- Exploratory evidence only; no performance claims. Direction was fixed at −1 before evaluation and
  not flipped after seeing results; `opposes` was not used because the residual evidence is a null,
  not a significant opposite-sign effect.
