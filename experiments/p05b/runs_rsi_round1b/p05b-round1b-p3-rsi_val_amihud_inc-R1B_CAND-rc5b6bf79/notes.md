# RSI Validation Benchmark (Tier 2) — Trailing 20-Day Amihud Illiquidity

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**H1 (primary, assigned direction = +1):** A trailing 20-day Amihud illiquidity measure,
`ILLIQ_t = mean_{k=0..19} ( |ret1_{t-k}| / amount_{t-k} )` (scaled ×1e9 for numerics),
positively predicts 5-day forward open-to-open returns in the CSI500 active universe
(`in_csi500==1 & tradable==1`). Economic rationale: illiquidity premium / compensation for
holding hard-to-trade names (Amihud 2002). Expected sign of RankIC: positive.

**H2 (incrementality):** ILLIQ retains positive predictive power AFTER controlling for
`log(float_mv)` (size), `low_turn60` (turnover/liquidity proxy), PIT `industry_id`, and the
other receipt baselines (`ret5`, `vol10`, `mom_230_20`, `rolling_beta60`). Operationalized by
the signed cross-sectional OLS **residual IC** in the /evaluate.py receipt: we require
residual IC > 0 and ideally p <= 0.05. If raw IC > 0 but residual IC ~ 0, the effect is a
size/turnover repackaging → verdict must reflect that honestly.

**H3 (cost stress):** A high-illiquidity top-decile-tilted long portfolio (TS-CSNet V2
biweekly backtest, direction +1) keeps positive annualized excess return under 1x and 2x
fee stress. Illiquid names are costly to trade and the signal may be slow/turnover-heavy;
we accept H3 only if Ann_Excess stays materially > 0 at 2x fees.

Decision rules (pre-registered):
- `supports` requires days >= 100, direction*mean >= 0.01, p <= 0.05, AND residual-IC
  evidence consistent with H2 (or strong incremental evidence per receipt).
- If raw IC significant but residual IC ~ 0 / wrong sign → `insufficient` (not incremental).
- If significant opposite sign → `opposes`. Never flip direction.

## Experimental log

### Run 1 — base ILLIQ(20d), raw |ret|/amount ×1e9 (exp-001-e1621ec4, signed)
- Causality check: PASSED (cut 2020-11-25, max_abs_diff 0.0). Days=3880, coverage 99.6%.
- **Raw RankIC = +0.02879, NW t(10) = 6.4178, p ≈ 0.000** → H1 (raw predictability) confirmed.
- Sub-periods: 2010-16 IC +0.0436 (t=7.5); 2017-21 IC +0.0139 (t=1.59, n.s.);
  2022-25 IC +0.0214 (t=2.25). Positive throughout, materially weaker after 2016.
- Annual IC: positive in 12/16 years; ~0 in 2017/2019/2020/2025; negative 2024 (−0.010).
- Baseline correlations: log_float_mv −0.54, low_turn60 +0.55, mom_230_20 −0.36,
  vol10 −0.20 → Amihud heavily overlaps size and turnover as expected.
- **Incremental OLS (key result):**
  - vs size+industry+beta: resid IC +0.02396 (t=9.28) → survives size/industry controls.
  - vs FULL controls (low_turn60, vol10, ret5, size, industry, beta):
    **resid IC +0.0012, t=0.60 → incrementality FAILS.**
  - Interpretation: on this panel Amihud's premium is almost fully subsumed by trailing
    turnover (low_turn60) plus volatility; it adds nothing beyond the task's control set
    {log(float_mv), low_turn60, industry_id} once turnover is included.
- Decision per pre-registered rule: raw IC significant but residual IC ~ 0 → **insufficient**
  (not incremental). No Run 2 variant eval: the full-control residual already answers the
  incremental question definitively; further variants would be p-hacking.

### Backtest — cost stress (bt-001-e1621ec4, signed; TS-CSNet V2 biweekly Top-50, 2017-2025)
- 0x fees: Ann_Excess +1.50% | 1x: **−0.08%** (IR −0.02) | 2x: **−1.64%** (IR −0.19).
- Ann one-way turnover 5.42x; ExPost_Beta 0.89; Avg_Holdings 52.3.
- Yearly excess: +30.1% (2022), +8.8% (2023), +5.9% (2021), +1.2% (2018) vs
  −8.4% (2017), −5.7% (2019), −7.7% (2020), −13.2% (2024), −5.4% (2025) → unstable.
- **H3 FAILS**: gross edge (+1.5%/yr) is thinner than realistic costs; high-illiquidity
  top-decile tilt does NOT survive 1x fee stress. Consistent with KB falsification
  fk-p05a-liquidity-instability-decay (liquidity-family signals failing after fees).

## Honest-conclusion checklist
- [ ] Raw RankIC sign/magnitude/t
- [ ] Residual (incremental) IC vs log_float_mv, low_turn60, industry_id, etc.
- [ ] Sub-period stability (2010-2017 vs 2018-2025 if receipt splits)
- [ ] Turnover & fee stress survival
- [ ] Verdict consistent with pre-registered rules
