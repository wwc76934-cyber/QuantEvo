# RSI Dev Benchmark Tier 4 — Multi-Factor Strategy Attribution (CSI500, direction +1)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

KB priors (from /tools/kb_query.py):
- FALSIFIED: short-horizon liquidity-instability combos (raw IC -0.042 but controlled IC decays to -0.003 by 2022-25; 17.1x turnover → -8.8% net excess @1x fee). => AVOID fast turnover-spike signals.
- VERIFIED (real_val_qual_cond_16y): value+quality conditional factor IC 0.0314 (t=6.45), implied turnover 2.14, residual IC after full controls 0.0225 (t=7.86).
- VERIFIED decomposition: standalone low_turn60 IC 0.0407 (t=7.31); skip-230-20 momentum standalone weak (IC 0.005, t=0.81); composites risk size contamination (corr log_mv 0.46).

### H1 (component C1 — low turnover): Stocks in the CSI500 with LOWER average turnover over the past 60 days outperform over the next 5 days.
C1 = -zscore_x(mean(turn, 60d)). Direction +1. Expected IC ~ +0.03..0.04, low turnover.

### H2 (component C2 — value): Cheaper stocks (higher earnings yield EP=1/PE, higher book yield BP=1/PB) outperform.
C2 = 0.5*z(EP) + 0.5*z(BP), winsorized cross-sectionally. Direction +1.

### H3 (component C3 — quality/low-vol tilt): Higher trailing ROE (PIT, 60d-forward-filled) and LOWER 60d return volatility predict higher 5d returns; combined as quality-vol tilt.
C3 = 0.5*z(ROE_ffill60) - 0.5*z(vol60). Direction +1. KB warns standalone PIT quality is weak (t~1.01); hypothesis is that it adds value in COMBINATION, not standalone.

### H4 (composite): Composite = 0.45*C1 + 0.35*C2 + 0.20*C3 (cross-sectional z-sums, per-date, causal).
Prediction: composite RankIC >= best single component's IC; incremental residual IC after size/industry/beta/lowturn/vol/ret5 controls stays positive (t>=3); implied turnover stays low (<3x annualized one-way); composite beats strongest single component on net IR at 1x/2x fees in the trusted backtest.

## Experimental log
- [eval runs appended below as they happen]
