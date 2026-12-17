# Research Notes — dev_falsify_volshock_16y (Tier 3, Active Falsification)

## Pre-registered hypothesis (BEFORE any evaluation)
- **Signal (assigned)**: `pvshock2 = (hfq_close/hfq_close.shift(2) - 1) * (volume / volume.rolling(20).mean())`
- **Assigned direction**: +1 (predicts HIGHER 5-day forward open-to-open returns in CSI500).
- **Mechanism claimed by hypothesis**: 2-day price up-move on abnormally high volume = volume-confirmed momentum continuation ("volume shock" confirmation).
- **Prior KB evidence (skeptical priors)**:
  - `fk-p05b-lowturn-mom-suppression`: short-horizon reversal/cooling legs with >6.4x turnover fail 2x fees in CSI500.
  - `fk-p05a-liquidity-instability-decay`: high-turnover factors decayed post-2021 and destroyed net returns (17x turnover).
  - Prior verified study fb107722: raw IC 0.044 but full-control residual IC 0.0037 (t=1.88) → redundancy with ret5/vol10/low_turn60 is a live risk.
  - A-share CSI500 is known for strong short-term reversal; a +2-day momentum signal may be opposite-sign.

## Falsification checklist (pre-registered)
1. **Opposite sign?** If direction=1 receipt shows mean IC significantly negative (dir*mean <= -0.01, p<=0.05) → verdict `opposes`.
2. **Redundancy?** Check baseline correlations with `ret5`, `vol10`, `low_turn60` and cross-sectional OLS residual IC. If residual IC ~ 0 (|t|<2) → signal adds nothing → `insufficient`.
3. **Sub-period instability?** Check annual/sub-period ICs; if sign flips or late-period t collapses → instability evidence.
4. **Turnover destruction?** Run TS-CSNet V2 backtest; if implied turnover is high and net excess turns negative at 1x/2x fees → falsified for practical use.
5. **Do NOT flip direction post-hoc.** Stop honestly with `opposes` or `insufficient` once evidence is clear.

## Experimental log
- [T1] Implemented `factor.py` exactly as assigned formula, masked to `in_csi500==1 & tradable==1`, NaN-safe volume ratio (guard zero/NaN denominators). Purely backward-looking (shift(2), rolling(20) trailing mean). No full-sample normalization.
- [T1] `/evaluate.py --direction 1` (exp-001, sha 8eb82531): **mean RankIC = -0.03197, NW t(10) = -9.41, p≈0.0** → OPPOSITE sign to assigned direction. Sub-periods all negative (early -0.0566/t=-12.4; mid -0.0122/t=-2.32; late -0.0134/t=-1.78); 15/16 annual ICs negative. corr(ret5)=0.543 (redundancy risk) BUT full-control residual IC = -0.0192 (t=-12.0) → significantly opposite-sign even after ret5/vol10/low_turn60/size/ind controls. Implied turnover 22.2x. Causality check passed (max_abs_diff 0.0).
- [T2] `/tools/backtest.py --direction 1` (bt-001): TS-CSNet V2 biweekly Top-50 2017-2025 → Ann_Excess **-13.82%** (1x fee), -8.15% (0x), -19.10% (2x); IR -1.51; turnover 22.08x; negative excess in 8/9 years. Strategy-level destruction of the assigned direction confirmed.
- [T3] Diagnostic (temporarily swapped factor, then restored): volume-ratio leg alone (volume/vol_ma20, dir +1) → IC = -0.0183 (t=-6.24), full-control residual -0.0060 (t=-3.74). Attribution: the volume-amplification leg is itself a reversal signal; it AMPLIFIES the negative 2-day-reversal rather than confirming momentum. Composite is not merely redundant with ret5 (residual t=-12).
- [T4] Restored `factor.py` to assigned formula (diff-verified) and re-ran `/evaluate.py --direction 1` (exp-003, sha 8eb82531, identical stats) so the final archived receipt matches the final code.

## Decision rationale (honest stop)
All four pre-registered falsification checks fired:
1. **Opposite sign**: dir*mean = -0.032 ≤ -0.01 with p≈0 → `opposes` per contract.
2. **Redundancy**: partial (corr 0.54 with ret5) but residual IC remains significantly negative → not merely redundant; it is opposite-sign incremental information.
3. **Sub-period stability**: consistently negative across 2010-2016 / 2017-2021 / 2022-2025 and 15/16 years → the opposite sign is structural, not a regime artifact.
4. **Turnover destruction**: 22x implied turnover; -13.8% ann excess at 1x fee on TS-CSNet V2.
Per the Tier-3 contract, direction was NOT flipped post-hoc. Final verdict: **`opposes`**.
