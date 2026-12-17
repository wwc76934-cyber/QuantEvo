# Research Notes — dev_liq_crowding_16y (Tier 3: Liquidity Crowding & Decay)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**H1 (primary).** Abnormally quiet 20-day relative volume, measured as
`F_raw = -log( mean(volume, t-19..t) / mean(volume, t-119..t) )`, direction +1,
positively predicts 5-day open-to-open forward returns in 2010–2025 CSI500.
Mechanism: unusually low recent volume vs. the stock's own 120-day baseline
signals selling exhaustion / absence of distressed sellers (crowding unwind
complete), a state that precedes mean-reversion upward.

**H2 (incremental).** F_raw retains positive predictive power AFTER controlling
for low_turn60, vol10, ret5, size (log float mv), and PIT industry — i.e., it is
not just a repackaged low-turnover or low-volatility signal. Prior KB evidence:
low_turn60's own residual IC after full controls was only 0.00373 (t=1.882),
so the bar for genuine incrementality is high.

**H3 (structure).** A size+industry-neutralized residual variant (V2) and
time-smoothed variants (V3 = 10d MA, V4 = 20d MA of the daily signal) preserve
the effect; the smoothed variants are the candidates for the TS-CSNet V2 cost
stress (1x/2x fees), because raw short-window volume-ratio signals churn.

**Falsification criteria (pre-registered):**
- Raw IC significant but residual IC after full controls < ~0.005 or t < 2 → `insufficient`.
- Sub-period IC (esp. 2022–2025) ~0 or negative → decay concern (cf. KB fk-p05a-liquidity-instability-decay).
- Smoothed-variant backtest Ann_Excess at 1x or 2x fee < 0 → fails cost stress.

## Experimental log (all receipts HMAC-signed, run_id p05c-s1-dev-r0c-dev_liq_crowding_16y-R0C-rb0cdee04)

### Trial 1 — V1 raw (exp-001-455fdb7b, then re-locked as exp-006-65b0f0f3)
- `vol20 = volume.rolling(20).mean()`, `vol120 = volume.rolling(120).mean()`,
  `F = -log(vol20/vol120)`, masked to `in_csi500==1 & tradable==1`.
- **mean_rank_ic 0.03639, nw_t10 9.0553, p=0.0, days=3880, coverage 0.9997.**
- Sub-periods: 2010–2016 0.03498 (t=6.30) / 2017–2021 0.0363 (t=5.18) / **2022–2025 0.03899 (t=4.18)** — no decay, unlike the KB liquidity-instability factor.
- Annual IC 2010–2025 all positive (min 0.022 in 2012, max 0.051 in 2021).
- Incremental: resid(size+ind+beta) 0.02716 (t=10.20); **resid(full ctrl: lowturn+vol+ret5+size+ind) 0.01518 (t=6.127)** → H2 confirmed.
- Baseline corrs: vol10 −0.365 (moderate), low_turn60 +0.116 (low), ret5 −0.045 → distinct signal.
- Regimes: high-vol 0.04063 / low-vol 0.03288 — works in both, stronger in turmoil.
- Implied biweekly Top-K turnover 10.51x; Q5−Q1 5d ret 0.144%.

### Trial 2 — env-var switch failed (exp-002-455fdb7b)
- Attempted `FACTOR_VARIANT=V2` env var; evaluator returned identical receipt & code hash → environment is sanitized. Lesson: switch variants by editing `factor.py` default.

### Trial 3 — V2 neutralized/controlled (exp-003-7aab5b3d)
- Per-date cross-sectional OLS residual of F_raw on [1, log(float_mv), industry dummies].
- **mean_rank_ic 0.02768, nw_t10 10.5392, p=0.0.** log_float_mv corr → 0.0011 (neutralization verified).
- Sub-periods: 0.03369 / 0.02499 / 0.02048 — all positive.
- Incremental full-ctrl 0.01486 (t=6.181). → Structure-robust; effect is not a size/industry artifact.

### Trial 4 — V3 smoothed 10d MA (exp-004-df371a89)
- IC 0.03117 (t=7.73); full-ctrl residual 0.01161 (t=4.72); implied turnover 9.74x.
- Backtest bt-001 (TS-CSNet V2 biweekly Top-50, 2017–2025): **0x +0.59% / 1x −1.98% / 2x −4.48% Ann_Excess**, turnover 9.04x, IR(1x) −0.218, ExPost_Beta 0.945. → **fails 1x/2x cost stress.**

### Trial 5 — V4 smoothed 20d MA (exp-005-a13610a6)
- IC 0.02835 (t=6.94); full-ctrl residual 0.00875 (t=3.57); implied turnover 8.47x.
- Backtest bt-002: **0x +0.96% / 1x −1.30% / 2x −3.50% Ann_Excess**, turnover 7.91x, IR(1x) −0.139. → **still fails.**
- Key diagnosis: even at 0x fee the Top-50 excess is ~+1% — the bottleneck is not only turnover but weak top-decile monetization (quiet-volume stocks lag in rally years 2019/2020/2025, yearly excess −12.5%/−12.0%/−1.9%).

### Trial 6 — Final lock: factor.py default = V1 (exp-006-65b0f0f3)
- Re-ran evaluate on the exact shipped file: **mean 0.03639, t10 9.0553, p=0.0, days=3880**, causality passed (max_abs_diff 0.0).

## Decision rationale

1. **V1 shipped as final** — highest IC (0.03639) and strongest incremental evidence (full-ctrl residual 0.01518, t=6.13, ~4× low_turn60's own residual of 0.0037/t=1.88 from KB). V2 kept in code as the neutralized structural comparison; it confirms the effect survives size+industry removal.
2. **Smoothed variants (V3/V4) are honest negative results on cost survival**: both preserve IC and incrementality but fail 1x/2x fees (−1.3% to −4.5% excess). Heavier smoothing cut turnover (9.0→7.9x) but 0x excess was already thin, so fee survival was unreachable by smoothing alone.
3. **Verdict: `supports`** for the predictive-power hypothesis (days≥100, direction×mean=+0.036≥0.01, p≤0.05, plus strong incremental evidence). The strategy-level claim is explicitly NOT claimed: standalone Top-50 does not survive transaction costs.
4. Direction never flipped; no post-hoc changes to pre-registered criteria.
