# RSI Dev Research Notes — Intraday Range Amplitude vs. Controls (Tier 2)

## Task
Test whether intraday high-low amplitude volatility `(hfq_high - hfq_low) / hfq_close`,
**negated** (lower amplitude ⇒ higher 5-day returns), delivers *incremental* predictive value
beyond `vol10`, `low_turn60`, `log(float_mv)`, PIT `industry_id` over 2010–2025.
Assigned direction: **+1** (factor value high ⇒ higher 5d return; factor = −amplitude).

## Pre-registered hypotheses (written before any evaluation)
- **H1 (raw):** Negated daily amplitude has positive mean RankIC vs 5d forward returns,
  but is expected to be substantially explained by low-vol / low-turnover / size effects.
- **H2 (smoothed):** A 10-day smoothed negated amplitude has higher IC and lower turnover
  than the raw daily version.
- **H3 (incremental):** After cross-sectional neutralization against vol10, low-turnover,
  log float MV, and PIT industry, the residual amplitude signal retains materially reduced IC.
  Success criterion for "genuine incremental value": controlled/residual IC keeps
  |t10| ≥ 3 and direction-consistent sign across 2010–2016 / 2017–2021 / 2022–2025.
- **H4 (strategy):** If incremental IC survives, the backtest must clear fee stress
  (Ann_Excess at 1x fee > 0) with turnover not far above the low-turn baseline (~4.7x/yr).

## KB context (queried before experiments)
- `low_turn60` standalone: IC 0.0407, NW t 7.31 — strong baseline to beat incrementally.
- Verified falsification (fk-p05a): fast liquidity signals decay post-2021 and fail after fees at high turnover.
- Rolling-ridge complexity doubled turnover and turned net excess negative → prefer simple, smoothed signals.

## Experimental log
| # | Exp ID | File | Variant | Direction | Key metrics | Decision |
|---|--------|------|---------|-----------|-------------|----------|
| 1 | exp-001-1924f6f5 | factor_amp_raw.py | raw daily −amp | 1 | IC 0.04087, t 9.26; incr full-ctrl IC 0.00901 (t 6.17); corr vol10 −0.56; turnover 18.2x | Noisy, most redundant; smooth it |
| 2 | exp-002-c989fe83 | factor_amp10.py | 10d smoothed −amp | 1 | IC 0.04908, t 8.35; incr full-ctrl IC 0.0204 (t 8.61); corr vol10 −0.82; turnover 12.7x | Best variant; adopt as final |
| 3 | exp-003-837dd575 | factor_resid.py | per-date cross-sectional residual of z(amp10) vs z(vol10), z(turn60), z(log_mv), industry dummies | 1 | IC 0.02185, t 9.05; sub-periods 0.027/0.013/0.024 (all t≥3.2); baseline corrs ≈0; turnover 19.9x | Confirms genuine incremental component; too noisy/turnover-heavy standalone |
| 4 | exp-004-15a9282c | factor_resid5.py | residual + 5d trailing smooth | 1 | IC 0.02048, t 8.16; incr 0.0171 (t 7.46); turnover 18.6x | Smoothing the residual adds little; drop |
| 5 | exp-005-c989fe83 | **factor.py** (final = amp10) | final confirmation run | 1 | mean 0.04908, t10 8.3479, p 0.0, days 3880; causality passed | Final |

Backtests (TS-CSNet V2, biweekly Top-50, CSI500 2017–2025):
- bt-001 amp10: 1x fee Ann_Excess **−4.67%**, IR −0.50, turnover 11.09x, 0x −1.59%, 2x −7.66%, ExPost_Beta 0.66.
- bt-002/003 resid: 1x fee Ann_Excess **−6.24%**, IR −1.04, turnover 18.56x, 0x −1.10%, 2x −11.09%, Beta 0.89.

## Decision rationale between iterations
1. Raw → smoothed: daily amplitude is noisy (daily rank autocorr 0.48); 10d smoothing raised IC
   (0.041→0.049), cut implied turnover (18.2x→12.7x), and — surprisingly — *raised* the
   host-side full-control incremental IC (0.009→0.020), so smoothing was kept.
2. Residualized form: implemented per-date cross-sectional OLS (all inputs are date-t data only;
   passed the harness prefix-causality check with max_abs_diff 0.0). It isolates the pure
   incremental component: IC 0.0219 (t 9.05) with near-zero correlation to every control
   (vol10 −0.058, low_turn60 0.019, size 0.0007). This is the direct evidence that amplitude
   carries information *not* contained in vol10/low_turn60/size/industry.
3. 5d smoothing of the residual did not reduce turnover meaningfully (18.6x) and slightly
   weakened IC → rejected; no further variants tried to conserve budget.
4. Final factor = amp10 (smoothed raw): best standalone IC, best incremental IC, lowest
   turnover, least-bad backtest. The residualized variant is retained as evidence, not as the
   final factor, because its standalone turnover (19.9x) is worse.
5. Strategy verdict is honestly negative: even at 0x fees both forms lose money in the Top-50
   long-only format (Q5−Q1 5d spread is only ~0.08%, so the signal is diffuse; the extreme
   low-amplitude tail of the universe does not monetize, and 11–19x turnover destroys the rest).
   This mirrors the KB falsification pattern (fk-p05a liquidity instability).

## Conclusion
- Standalone predictive value: **supported** (IC 0.049, t 8.35, positive in every year 2010–2025).
- Incremental value beyond vol10/low_turn60/log_mv/industry: **statistically supported but modest**
  (residual IC ≈ 0.018–0.020, t ≈ 7.5–8.6; ~40% of standalone IC survives; 82% rank correlation
  with vol10 shows heavy overlap with the low-volatility effect).
- Strategy monetization: **rejected** — negative excess at 0x/1x/2x fees in the trusted backtest.
