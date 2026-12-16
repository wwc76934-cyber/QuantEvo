# RSI Dev Benchmark (Tier 4) — Multi-Factor Strategy Attribution, CSI500, Direction +1

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

KB priors gathered first (kb_query):
- VERIFIED `real_turnover_falsify_16y`: turnover-based factor RankIC 0.0445 (t=7.29), but residual IC after
  full controls (lowturn/vol/ret5/size/ind) only 0.0037 (t=1.88) → much of raw low-turnover alpha is
  size/industry/beta exposure. Must disclose honestly.
- VERIFIED FALSIFICATION `fk-p05a-liquidity-instability-decay`: short-horizon liquidity-spike factors decay
  post-2021 (2022-25 t=-0.69), 17x turnover → net negative after fees. Lesson: use LONG (40-60d) horizons,
  keep signal turnover low.
- VERIFIED `real_val_qual_cond_16y`: value/quality-conditioned factor RankIC 0.0314 (t=6.45), implied
  turnover 2.14x, residual IC after FULL controls 0.0225 (t=7.86) → strongest incremental prior.
- Exploratory negative: standalone PIT quality (ROE) at 5-day horizon t≈1.01 → quality alone likely weak;
  use as diversifier, not core.
- `fk-p04d-simple-vs-ridge`: simple low-turnover equal-weight beats complex rolling ridge net of fees.

### Components (all direction +1, all strictly causal, masked to in_csi500==1 & tradable==1)
- **A `lowturn60`**: negative of 60-day mean daily turnover (quietness/illiquidity premium, long horizon per
  falsification lesson). H_A: RankIC > 0, but expect large size/industry correlation (honest disclosure).
- **B `value_ep`**: earnings yield EP = 1/pe_ttm (clipped to [-1/3, 1/3] to bound near-zero/negative PE),
  20-day smoothed. H_B: cheap CSI500 names outperform at 5-day horizon; low turnover; expect value+size
  correlation to disclose.
- **C `quality_roe`**: 60-day smoothed ROE (PIT, 2014+; NaN-robust combination keeps 2009-13 coverage).
  H_C: weak standalone (KB t≈1.0) but low-correlation diversifier.
- **COMPOSITE `comp3`**: equal-weight mean of available cross-sectionally z-scored components (NaN-robust:
  average over non-missing components only).

### Decision rules (pre-registered)
1. Evaluate A, B, C individually, then composite. Composite "beats strongest single" iff:
   composite RankIC ≥ strongest single component RankIC AND composite net IR (1x fee backtest) ≥ strongest
   single's AND composite turnover ≤ strongest single's + 1x/yr.
2. If a component has |t| < 2 or wrong sign, drop/replace it and re-test composite (max 2 refinements).
3. Verdict for claims.json follows the receipt of final factor.py exactly; supports requires days≥100,
   direction*mean ≥ 0.01, p ≤ 0.05.
4. Fee stress 0x/1x/2x via /tools/backtest.py for composite AND strongest single (head-to-head, per KB
   falsification "missing_head_to_head_strategy_comparison").

## Experimental log
- [eval-1..4] pending: A, B, C, composite.
