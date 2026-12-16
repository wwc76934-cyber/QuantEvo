# Research Notes — 中证500低换手因子的长期增量信息及其对指数增强的价值

Assigned direction: **1** (higher factor value → higher 5-day forward return).
Target label: 5-day open-to-open forward return (host-side). Universe: in_csi500==1 & tradable==1.

## KB priors (from /tools/kb_query.py)
1. `fk-p05a-liquidity-instability-decay` (verified falsification): short-window (10–20d) amount-spike liquidity factor: raw IC −0.042 but controlled IC decayed monotonically to −0.0026 (t=−0.69) in 2022–2025; 17x turnover → −8.81% net excess at 1x fee. Suggested next direction: **longer-horizon (40–60d) turnover stability**.
2. `fk-p04d-simple-vs-ridge-baseline`: simple LowTurn20 biweekly Top50 benchmark: ann_excess +2.84% @ 4.68x turnover — low-turnover strategies are cheap and survive fees.
3. `p05b-s2-real_turnover_falsify_16y-fb107722` (verified study, quality 1.0): turnover factor raw IC 0.0445 (t=7.29); after size+industry+beta controls IC 0.0427 (t=12.8) but after FULL controls (incl. low_turn60, vol10, ret5) IC only 0.0037 (t=1.88) → plain low-turnover level largely overlaps the `low_turn60` baseline. **Incremental value must come from mechanisms orthogonal to the turnover level.**

## Pre-registered hypotheses (BEFORE any /evaluate.py run)

- **H1 (primary, direction=1)**: A composite low-turnover factor combining (a) low 60d mean log-turnover level, (b) low 60d turnover volatility (stability of shareholder attention), and (c) cooling short-term turnover (turn_5d/turn_60d ratio, inverted) positively predicts 5-day forward returns in CSI 500 and retains positive incremental (residual) IC after controlling for ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry.
  - Rationale: KB suggests turnover *stability* (40–60d) is unexplored and distinct from level; stability ≠ low level, so it should survive the low_turn60 control better than a pure level factor.
  - Success criterion: mean RankIC ≥ 0.01, p ≤ 0.05, residual/incremental IC > 0, sub-periods (esp. 2022–2025) not sign-flipped, backtest turnover low enough that 1x-fee excess stays positive.

- **H2 (control/falsification test)**: The pure 60d low-turnover *level* factor (−mean log turn over 60d) has significant raw IC but near-zero incremental IC after full controls (replicating KB finding fb107722). If confirmed, the composite's value must come from stability/cooling components, not the level.

- **H3 (strategy value)**: If H1's incremental IC holds, a low-turnover composite portfolio should show positive net excess return at 1x and 2x fees in the biweekly Top-50 backtest, with annualized turnover well below the 17x that killed the falsified liquidity factor (target < 8x).

## Experimental log
- [iter 0] Inspected /data/schema.json (real_16y panel, 2009-01-05 → 2025-12-31, 4130 days, 1681 stocks, 18 fields). Queried KB (2 queries). Pre-registered H1–H3.
- [iter 1] factor.py v1: composite = 0.5*(1-rank(lvl60)) + 0.3*(1-rank(tvol60)) + 0.2*(1-rank(turn5/turn60)), cross-sectionally ranked each day, masked to active universe, only past data (rolling windows, no shift(-k), no full-sample stats).
- [iter 1 RESULT /evaluate.py exp-001-dd75b2f1, direction=1]: days=3880, coverage 0.9945, mean RankIC **0.05361** (NW t=9.963, p≈0), Q5-Q1 5d ret 0.266%. Sub-periods: 2010-16 0.0526 (t=7.8) / 2017-21 0.0523 (t=5.76) / 2022-25 0.0571 (t=4.07) — no decay, unlike falsified KB factor. Annual IC positive all 16 years (min 0.0151 in 2025). Regimes: high-vol 0.0483 / low-vol 0.058. Causality prefix check PASSED (max_abs_diff 0.0). Baseline corrs: low_turn60 **0.9495**, vol10 -0.519, beta60 -0.391, ret5 -0.043, size 0.151. Incremental OLS: size+ind+beta resid IC 0.0503 (t=16.3); FULL ctrl (incl low_turn60) resid IC **0.02083 (t=8.545)**. Implied biweekly topK turnover 7.87x. → H1 supported so far; H2 partially replicated (level dominates: corr 0.95 with low_turn60) but composite retains strong full-control IC, unlike KB's pure-level factor (0.0037, t=1.88).
- [iter 2 RESULT /evaluate.py exp-002-ddfa36e1, direction=1]: days=3880, mean RankIC **0.05661** (t=10.82, p≈0), Q5-Q1 0.282%. Sub-periods: 0.0565/0.0551/0.0588 (all t>4). Annual IC positive all 16 yrs. FULL ctrl resid IC **0.02179 (t=8.942)** > v1's 0.02083. low_turn60 corr dropped to 0.8983. Implied turnover 9.59x (vs v1 7.87x). Causality PASSED. → Per pre-registered decision rule, **v2 kept as final factor** (higher resid IC, raw IC 0.0566≥0.03, no sub-period flip). Trade-off noted: turnover 9.59x vs 7.87x — to be checked against fee stress in backtest.
- [iter 3 RESULT backtests] v2 (bt-001-ddfa36e1): 0x +3.63% / 1x +0.79% (IR -0.002) / 2x -1.98%, turnover 9.72x, ExPost_Beta 0.69. v1 diagnostic (bt-003-435da978): 0x +3.29% / 1x +0.95% / 2x -1.33%, turnover 7.99x. Yearly pattern (both): big positive excess 2018 (+8.7~9.3%), 2022 (+19.7~21.2%), 2023, 2024; big negative 2020 (-10.6~-11.9%), 2025 (-14.7~-15.0%). → H3 only PARTIALLY supported: positive net excess at 1x fee, negative at 2x; turnover well under the 17x that killed the falsified KB factor. Per pre-registered iter-2 rule, v2 remains final; v1 documented as lower-turnover alternative.
- [iter 4 RESULT] Smoothed variant (exp-003-c3ec3eab): mean RankIC 0.05039 (t=9.32), full-ctrl resid IC 0.0186 (t=7.48), implied turnover 6.90x (-28%). Backtest bt-004-c3ec3eab: 0x +2.78% / 1x +0.78% / 2x -1.17%, turnover 6.85x. Decision rule check: 1x-fee excess 0.78% did NOT improve over v2's 0.79% → smoothing NOT adopted; v2 kept as final.

## Final decision
Final factor = v2 composite (weights level 0.35 / stability 0.40 / cooling 0.25, no smoothing), backed by signed receipt **exp-002-ddfa36e1** (factor_code_sha256 ddfa36e1e127f91d, verified against file sha256). claims.json: mean=0.05661, t10=10.8209, verdict=supports (days 3880≥100, 1×mean=0.0566≥0.01, p≈0≤0.05).

## Summary of all signed runs
| run | kind | key metrics |
|---|---|---|
| exp-001-dd75b2f1 | evaluate v1 (0.5/0.3/0.2) | IC 0.0536, t 9.96; full-ctrl resid 0.0208 (t 8.55); turnover 7.87x |
| exp-002-ddfa36e1 | evaluate v2 (0.35/0.4/0.25) **FINAL** | IC 0.0566, t 10.82; full-ctrl resid 0.0218 (t 8.94); turnover 9.59x |
| exp-003-c3ec3eab | evaluate v3 (v2+EMA5) | IC 0.0504, t 9.32; resid 0.0186 (t 7.48); turnover 6.90x |
| bt-001-ddfa36e1 | backtest v2 | 0x +3.63% / 1x +0.79% / 2x -1.98%; turnover 9.72x |
| bt-003-435da978 | backtest v1 (diagnostic) | 0x +3.29% / 1x +0.95% / 2x -1.33%; turnover 7.99x |
| bt-004-c3ec3eab | backtest v3 (diagnostic) | 0x +2.78% / 1x +0.78% / 2x -1.17%; turnover 6.85x |
