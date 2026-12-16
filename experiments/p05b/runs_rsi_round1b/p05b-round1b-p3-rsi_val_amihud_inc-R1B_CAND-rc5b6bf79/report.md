# Research Report — Trailing 20-Day Amihud Illiquidity (Tier 2 Incremental Test)

**Task:** `rsi_val_amihud_inc` · **Direction:** +1 (more illiquid → higher 5-day returns) · **Panel:** real 16y CSI500, 2009-2025 (4,130 days, 1,681 stocks)
**Factor:** `ILLIQ_t = mean_{k=0..19}(|ret1_{t-k}| / amount_{t-k}) × 1e9`, ≥10 valid days per window, masked to `in_csi500==1 & tradable==1`. Strictly causal (rolling window ending at t; causality check passed, max_abs_diff 0.0).

## Verdict: `insufficient` — a real raw premium that is NOT incremental and NOT net-of-cost exploitable

## 1. Raw predictability (H1) — confirmed
Signed receipt `exp-001-e1621ec4`: **RankIC = +0.02879, Newey-West t(10) = 6.4178, p ≈ 0.000**, 3,880 days, coverage 99.6%. Q5−Q1 5-day spread +0.22% per rebalance. Daily rank autocorr 0.995 (very slow signal).

## 2. Incrementality (H2) — fails against the task's control set
Baseline cross-sectional correlations: `log_float_mv` **−0.54**, `low_turn60` **+0.55**, `mom_230_20` −0.36, `vol10` −0.20 — Amihud is largely small-cap + low-turnover repackaged.

| Control set | Residual IC | NW t(10) |
|---|---|---|
| size + industry + beta | **+0.0240** | 9.28 |
| full (low_turn60, vol10, ret5, size, industry, beta) | **+0.0012** | **0.60** |

Beyond size and industry the premium survives (t=9.3), but adding **trailing turnover (`low_turn60`)** — plus vol10/ret5 — collapses it to noise (t=0.6). Against the task's specified controls {log(float_mv), low_turn60, industry_id}, Amihud adds **no incremental predictive power**. The illiquidity premium on this panel is a turnover/size effect measured in price-impact units.

## 3. Sub-period stability
Positive in all three regimes but decaying: 2010-16 IC +0.0436 (t=7.5) → 2017-21 +0.0139 (t=1.59, n.s.) → 2022-25 +0.0214 (t=2.25). Annual IC positive in 12/16 years, ≈0 in 2017/2019/2020/2025, negative in 2024 (−0.010). High-vol vs low-vol causal regimes nearly identical (+0.0275 / +0.0299) — not a volatility-timing artifact.

## 4. Strategy & cost stress (H3) — fails
Signed receipt `bt-001-e1621ec4` (TS-CSNet V2, biweekly Top-50, 2017-2025, direction +1):

| Fees | Ann_Excess | IR |
|---|---|---|
| 0x | +1.50% | — |
| 1x | **−0.08%** | −0.02 |
| 2x | **−1.64%** | −0.19 |

Turnover 5.42x one-way/yr, ExPost_Beta 0.89, 52.3 avg holdings. Yearly excess is unstable: +30.1% (2022) and +8.8% (2023) offset by −13.2% (2024), −8.4% (2017), −7.7% (2020), −5.7% (2019), −5.4% (2025). The gross edge (+1.5%/yr) is thinner than realistic transaction costs; the high-illiquidity tilt **does not survive 1x fee stress**. Consistent with KB falsification `fk-p05a-liquidity-instability-decay` (liquidity-family signal, 17x turnover, negative net excess).

## 5. Conclusion
- **Raw effect:** strong, statistically robust illiquidity premium (t=6.4) — H1 supported.
- **Incremental effect:** none beyond turnover/size/industry (residual t=0.6) — H2 rejected.
- **Net exploitability:** negative after fees — H3 rejected.
- Per pre-registered decision rules → **`insufficient`** (raw IC significant and correctly signed, but the hypothesis as posed — *incremental* predictive power — is falsified; honest negative on the incrementality claim).

## 6. Limitations
- Single evaluator pipeline; residualization is linear OLS on the host side — a nonlinear or rank-based control could in principle leave a small residual effect, but t=0.6 leaves little room.
- Backtest covers 2017-2025 (exposed historical panel); no market-impact modeling, and illiquid names are precisely where impact costs are worst — the 2x result is likely optimistic.
- Fundamentals (2014+) unused; factor is purely price/volume-based by design.
- 12/16 positive annual ICs show the premium is real but episodic; the mid-period (2017-21) weakness coincides with quant-strategy crowding in CSI500.

## Artifacts
- `factor.py` — final causal implementation (matches receipt `exp-001`, code sha `e1621ec4…`)
- `notes.md` — pre-registered hypotheses, decision rules, full experimental log
- `claims.json` — verdict `insufficient`, mean 0.02879, t10 6.4178 (exact receipt values)
