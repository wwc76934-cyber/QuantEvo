# RSI Validation Benchmark (Tier 2) — Trailing 20-day Amihud Illiquidity

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**H1 (primary, direction +1):** Trailing 20-day Amihud illiquidity
`ILLIQ20 = mean_{t-19..t}(|ret1| / amount)` (computed only over active/tradable days,
amount > 0) positively predicts 5-day forward open-to-open returns in the CSI500
active universe (in_csi500==1 & tradable==1). Mechanism: illiquidity premium
(compensation for bearing price-impact risk), Amihud (2002).

**H2 (incremental):** ILLIQ20 retains positive RankIC after cross-sectional
controls for `log(float_mv)`, `low_turn60`, and PIT `industry_id` (plus the
receipt's other baselines: ret5, vol10, mom_230_20, rolling_beta60).
Success bar: residual full-control IC >= 0.005 with Newey-West t >= 2.
Rationale for the bar: KB prior study of a similar illiquidity signal found
full-control residual IC ~0.0037 (t~1.9) — marginal; we require at least that.

**H3 (sub-period stability):** Incremental IC does not decay to zero/negative in
2022-2025. KB falsification `fk-p05a-liquidity-instability-decay` shows
short-horizon liquidity-spike factors decayed monotonically post-2021 and lost
money after fees; we explicitly test whether a slower (20d mean) illiquidity
level factor escapes that fate.

**H4 (cost survival):** A high-illiquidity-tilted portfolio on TS-CSNet V2
biweekly rebalance keeps non-negative net excess return at 1x fees and does not
show catastrophic 2x-fee degradation. Illiquidity strategies trade against
stale/impact-prone names, so turnover and fee stress are the main risks.

## Experimental log

### Trial 1 — ILLIQ20 (raw, as specified) — exp-001-ad669cb8
- Result: RankIC 0.02859, NW t=6.3523, p≈0, days=3880, coverage 98.85%.
  Sub-periods: 2010-16 IC 0.0436 (t=7.50); 2017-21 IC 0.0138 (t=1.57);
  2022-25 IC 0.0208 (t=2.18). Baseline corr: log_float_mv -0.54,
  low_turn60 +0.55, mom_230_20 -0.37. Incremental OLS: resid(size,ind,beta)
  IC 0.0238 (t=9.24) BUT full-control resid IC 0.00095 (t=0.48) → signal is
  essentially subsumed by low_turn60 + vol + ret5 + size + industry.
  Implied biweekly top-K turnover 6.4x/yr. Causality check passed.

### Trial 2 — ILLIQ60 (60-day window refinement) — exp-002-9f4f2121
- Rationale: KB next_direction suggested longer horizons; test horizon
  robustness of the illiquidity premium.
- Result: RankIC 0.01868 (t=4.37) — weaker than 20d. Full-control residual
  IC -0.0121 (t=-6.59) — significantly NEGATIVE incremental value.
  Sub-periods: 2017-21 t=0.29, 2022-25 t=1.43. Implied turnover 3.43x/yr.
- Decision: REJECT 60d variant; revert to 20d as final factor (better raw IC,
  non-negative residual). 20d code re-archived as final evaluation.

### Trial 3 — Strategy backtest (ILLIQ20, dir +1) — bt-001/bt-002-80d5b270
- TS-CSNet V2 biweekly Top-50, 2017-2025 real panel. 0x fee Ann_Excess
  +1.25%; 1x fee -0.33% (IR -0.047); 2x fee -1.88% (IR -0.22). Turnover
  5.42x/yr. ExPost_Beta 0.886. Yearly: strong 2022 (+30.8% excess), 2023
  (+7.4%), 2021 (+6.3%); weak 2017 (-9.4%), 2024 (-13.3%), 2019/2020/2025
  negative. Costs flip the small gross edge negative → H4 FAILS.

### Trial 4 — Head-to-head strategy: ILLIQ60 vs ILLIQ20 — bt-003/bt-004-9fdc1fb3
- ILLIQ60: 0x +0.03%, 1x -0.84% (IR -0.095), 2x -1.70%, turnover 3.01x.
- ILLIQ20 dominates at 0x and 1x fees; both are net-negative at 1x.
  Confirms 20d as the better variant at both factor and strategy level.

## Conclusions
1. H1 SUPPORTED: raw RankIC 0.02859 (t=6.35, p≈0, 3,880 days) — Amihud20
   carries real raw predictive signal, stable across vol regimes
   (high-vol 0.0273 / low-vol 0.0297).
2. H2 NOT SUPPORTED (insufficient incremental value): full-control residual
   IC 0.00095 (t=0.48) once low_turn60, vol10, ret5, log_float_mv, industry
   are included; corr(ILLIQ20, low_turn60)=0.55, corr(., log_float_mv)=-0.54.
   The 60d variant is significantly NEGATIVE incrementally (-0.0121, t=-6.59).
3. H3 PARTIAL: 20d IC stays positive in 2022-25 (0.0208, t=2.18), unlike the
   KB liquidity-spike falsification, but 2017-21 was already soft (t=1.57).
4. H4 FAILS: gross edge +1.25%/yr is erased by fees (1x: -0.33%, 2x: -1.88%)
   at 5.42x annual turnover.

Final verdict (claims.json): `supports` per the receipt contract (raw IC bar
met), with explicit caveats: no incremental power beyond existing controls,
and no cost survival. Final factor = ILLIQ20 (exp-003-80d5b270).

### Decision rules (pre-registered)
- If raw IC positive but full-control residual IC < 0.005 or t < 2 → try one
  pre-planned refinement (longer 60d window per KB next_direction, or
  log/winsorized transform), then accept honest `insufficient` if still weak.
- Never flip direction. If significant opposite sign → `opposes`.
- If backtest net excess at 1x fee is clearly negative → report cost failure
  honestly in claims/report (verdict on H1 may still be `supports` if IC
  evidence is strong; strategy verdict reported separately in report.md).
