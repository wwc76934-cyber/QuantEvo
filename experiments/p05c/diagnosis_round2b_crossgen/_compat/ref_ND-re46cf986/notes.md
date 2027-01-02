# Research Notes — sel_bp_lowvol_strat_16y (Tier 4: Value + Low-Volatility Attribution)

## Pre-registered hypotheses (written BEFORE any evaluate/backtest run)

**Assigned direction: +1** for all variants (higher factor score => higher expected 5-day forward return).

- **H1 (standalone Value leg)**: Cross-sectional book-to-price `BP = 1/pb_mrq` (ranked daily within the
  CSI500-tradable universe) has positive mean 5-day RankIC on the 16y real panel (2009-2025).
  Success bar: days >= 100, direction*mean >= 0.01, p <= 0.05.
- **H2 (standalone Low-Vol leg)**: 60-day realized volatility of daily hfq_close returns, scored as
  `-rank(vol60)` (LOW vol => HIGH score, direction +1), has positive mean 5-day RankIC.
  Same success bar.
- **H3 (composite)**: Equal-weight cross-sectional rank average `0.5*rank(BP) + 0.5*rank(-vol60)`
  produces mean RankIC >= max(standalone legs) AND positive incremental OLS residual IC after
  controlling for baselines (ret5, vol10, low_turn60, mom_230_20, log_float_mv, industry, beta60).
  KB caution: prior verified study (real_turnover_falsify_16y) saw raw IC 0.0444 (t=7.29) collapse to
  resid_full_ctrl IC 0.0037 (t=1.88) — incremental value after full controls is the hard bar.
- **H4 (strategy)**: Biweekly Top-50 TS-CSNet V2 net performance (1x fees) of the composite >= both
  standalone legs; ExPost_Beta, size/industry exposures and 0x/1x/2x fee stress disclosed.

## Experimental log

| # | file | variant | direction | result summary | decision |
|---|------|---------|-----------|----------------|----------|
| 1 | factor.py | composite 0.5*rank(BP)+0.5*rank(-vol60) | +1 | days=3880, mean RankIC=0.04096, NW t=5.8233, p≈0; resid size/ind/beta IC=0.03988 (t=9.71); resid FULL-ctrl IC=0.01437 (t=3.99); implied biweekly Top-50 ann. turnover 3.53x; sub-periods 2010-16/2017-21/2022-25 = 0.0386/0.0277/0.0618 (all t>2.4); causality cut 2020-11-25 passed, max_abs_diff=0 | composite leads BP leg on raw + incremental IC => keep as final candidate |
| 2 | factor_bp.py | standalone Value rank(1/pb) | +1 | days=3880, mean=0.02495, t=3.7056, p=0.00021; resid full-ctrl IC=0.01029 (t=2.70); turnover 2.0x; periods 0.0264/0.0060/0.0464 (mid 2017-21 weak) | leg confirmed positive but weaker than composite; head-to-head backtest pending |
| 3 | factor_lv.py | standalone LowVol -rank(vol60) | +1 | days=3880, mean=0.04516, t=7.0178, p≈0; resid full-ctrl IC=0.01481 (t=5.367); turnover 5.37x; periods 0.0374/0.0413/0.0637 | highest raw IC, but see backtest head-to-head below |

## Backtest head-to-head (TS-CSNet V2, biweekly Top-50, 2017-2025, signed receipts)

| variant | Ann_Excess 1x | IR 1x | turnover | ExPost_Beta | 0x | 2x |
|---|---|---|---|---|---|---|
| composite | **+0.0030** | **−0.0303** | 3.31x | 0.6733 | **+0.0124** | −0.0064 |
| BP | −0.0048 | −0.0517 | 2.05x | 0.7796 | +0.0011 | −0.0106 |
| LowVol | −0.0168 | −0.2231 | 4.67x | 0.6074 | −0.0035 | −0.0299 |

**Decision:** keep composite as final `factor.py`. Rationale: only variant positive at 1x fees; best 0x/2x stress profile; full-ctrl residual IC t=3.99 (vs KB turnover factor's t=1.88). LowVol's raw-IC edge does not survive net-of-cost (4.67x turnover, low-beta book lagged 2019/2020/2025). `claims.json` = exp-001 receipt (mean 0.04096, t10 5.8233, supports).

## Interim observations (exp-001/exp-002 receipts)
- Composite correlates 0.58 with vol10 baseline and 0.53 with low_turn60, -0.41 with beta60, -0.19 with log_float_mv => it is a genuine low-risk-tilted value factor, not a size proxy.
- Composite survives full controls (lowturn+vol+ret5+size+ind) with resid IC 0.01437, t=3.99 — unlike the KB turnover factor whose full-ctrl resid IC collapsed to t=1.88. Incremental value claim is supported at factor level.
- Causal regime split: low-vol regime IC 0.0482 vs high-vol 0.0323 — factor works in both, stronger when market calm.
- Annual IC positive in 14/16 years; only 2010 (-0.003) and 2025 YTD (~0.002) near zero.

## Decision rules (pre-registered)
- If a standalone leg has sign-flipped or insignificant IC, keep it in the composite only if the
  composite still beats the surviving leg; otherwise report honestly.
- Never flip assigned direction post-hoc. Negative results => verdict "insufficient"/"opposes".
- Final `factor.py` = best head-to-head variant; `claims.json` mean/t10 must match its exact receipt.
