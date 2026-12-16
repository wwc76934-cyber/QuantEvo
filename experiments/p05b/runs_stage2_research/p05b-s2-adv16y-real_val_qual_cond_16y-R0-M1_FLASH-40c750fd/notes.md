# Research Notes — Cross-Regime Value & Quality Complementarity (2009–2025 CSI500)

Assigned direction: **+1** (long high value/quality). Model-call budget: 30. Evals used: 0 at pre-registration.

## Context from KB (queried before pre-registration)
- `fk-p04d`: standalone PIT quarterly quality showed weak 5-day RankIC (exploratory NW t≈1.01) in 2014–2025 CSI500.
- `fk-p05a-lowturn-vs-momentum-decomp`: `low_turn60` standalone IC≈0.0407 (t=7.31) dominates; composites dilute to ≈0.027 with 0.46 size correlation. Bar to clear: **incremental** value beyond low-turn/size/beta/industry.
- `fk-p05a-liquidity-instability-decay`: fast liquidity signals decay post-2021 and die after fees → prefer slow, stable signals.

## Pre-registered hypotheses (before any /evaluate.py run)
- **H1 (composite efficacy):** An equal-weighted composite of value (EP=1/pe_ttm, BP=1/pb_mrq) and PIT quality (roe, gross_margin, cfo_per_share, np_yoy) has positive 5-day RankIC in the CSI500 active universe. Direction +1.
- **H2 (incrementality):** The composite retains significantly positive RankIC after cross-sectional OLS neutralization vs ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry (i.e., fundamentals are not repackaged low-turnover/size exposure).
- **H3 (regime complementarity):** Incremental IC is regime-dependent: larger in high causal-volatility regimes and heterogeneous across 2014–2017 / 2018–2021 / 2022–2025; the quality leg contributes more in high-vol regimes.

## Decision tree (pre-registered)
1. Run composite (v1), value-only (v2), quality-only (v3) in one batch → locate signal source.
2. If H1 fails but a leg works → refine that leg (winsorization, smoothing, interaction value×quality).
3. If H1 passes but residual (H2) IC ≈ 0 → fundamentals are redundant → honest `insufficient` verdict on incrementality.
4. Strongest candidate by residual IC + sub-period stability → `/tools/backtest.py`, then final deliverables.

## Experimental log
(exp entries appended below after each signed receipt)

### exp-001 factor_v1.py — H1 composite (0.5·value[EP+BP] + 0.5·quality[roe,gm,cfps,npy])
IC 0.02875 (t=5.30, p≈0), causality PASS. Sub-periods 0.0306/0.0240/0.0315 (all +). Resid full-ctrl IC 0.01856 (t=6.29). Turnover 2.77. → H1 supported.

### exp-003 factor_v2.py — H1a value-only (EP+BP)
IC 0.03339 (t=5.32). Resid full-ctrl 0.01969 (t=5.89). Turnover 2.28. Stronger than composite → quality dilutes.

### exp-004 factor_v3.py — H1b quality-only (roe,gm,cfps,npy)
IC 0.00205 (t=0.40, p=0.69) — NULL. 2022–2025 even −0.0122 (t=−1.6). Confirms KB fk-p04d. Quality has no standalone 5-day signal.

### exp-005 factor_v4.py — EP-only
IC 0.03143 (t=6.45). Resid full-ctrl 0.02247 (t=7.86) — BEST incremental value. Sub-periods 0.0299/0.0291/0.0371 (most stable). Turnover 2.14 (lowest). Regimes: high-vol 0.0304 vs low-vol 0.0323.

### exp-006 factor_v5.py — 0.75·value + 0.25·quality
IC 0.03456 but resid full-ctrl 0.02023 (t=4.92), mid-period weak (0.0217). Quality tilt degrades residual IC and stability.

### exp-007 factor_v6.py — value + 0.5·quality·1[value>median] interaction
IC 0.03243 (t=5.26). Resid full-ctrl 0.01904 (t=5.71). Interaction does not beat EP-only.

## Decision rationale
- All quality formulations (standalone, equal blend, tilted blend, value-conditional interaction) fail to add incremental value over EP alone at the 5-day horizon; every added quality weight lowers residual IC (0.0225 → 0.0202/0.0190/0.0186) and stability.
- H3 regime complementarity NOT supported: value IC is slightly weaker in high-vol regimes (0.0304 vs 0.0323); quality is null in both regimes.
- **Final factor: EP-only (factor_v4 → factor.py).** Honest verdict: value supports (+1); quality is redundant/insufficient.
- Next: final signed receipt on factor.py + TS-CSNet V2 backtest for strategy attribution.

### exp-008 factor.py (FINAL, = factor_v4) — signed receipt
IC 0.03143 (t=6.4478, p≈0), causality PASS (cut 2020-11-25, diff 0.0). Resid full-ctrl 0.02247 (t=7.86). Sub-periods 0.0299/0.0291/0.0371. Regimes high-vol 0.0304 / low-vol 0.0323. Turnover 2.14.

### bt-001 backtest (TS-CSNet V2 biweekly Top-50, 2017–2025)
1x fee: Ann_Excess −1.03%, IR −0.100, turnover 2.22x, ExPost Beta 0.774. 0x −0.40%, 2x −1.65%. Yearly: +11.1% (2017), +15.6% (2022), +6.7% (2023) vs −17.4% (2020), −12.2% (2025). Incremental IC does NOT translate to long-only top-K excess; failure is regime concentration in growth-led rallies, not costs.

## Final verdict
- Value (EP): **supports** direction +1 (IC 0.0314, t=6.45; residual t=7.86 after all controls; positive all sub-periods).
- Quality: **falsified as incremental signal** at 5-day horizon (null standalone; degrades every blend/interaction).
- Regime complementarity (H3): **not supported** (value slightly weaker in high-vol; quality null in both).
- Strategy: honest negative — −1.03% ann. excess at 1x fee despite best-in-class residual IC.
