# Research Report: Trailing 20-Day Amihud Illiquidity (rsi_val_amihud_inc)

## Hypothesis
Trailing 20-day Amihud illiquidity, `ILLIQ20 = mean(|ret1|/amount)` over days t-19..t
(computed only over active, tradable days with amount > 0), positively predicts 5-day
forward open-to-open returns in the CSI500 active universe (`in_csi500==1 & tradable==1`).
Assigned direction: **+1** (more illiquid → higher future returns), per the Amihud (2002)
illiquidity-premium mechanism.

## Final factor (`factor.py`)
- `ret1 = hfq_close/hfq_close.shift(1) - 1`; `illiq = |ret1|/amount` where tradable, in-universe, amount > 0.
- 20-day rolling mean (min_periods=10 valid days), final-masked to the active universe; NaN elsewhere.
- Strictly causal: no future shifts, no full-sample statistics. Host causality check **passed**
  (prefix cut 2020-11-25, max_abs_diff 0.0). Smoke-tested for lookahead before evaluation.

## Exact receipt metrics (final evaluation, exp-003-80d5b270, 3,880 days, coverage 98.85%)
| Metric | Value |
|---|---|
| Mean RankIC | **0.02859** |
| Newey-West t(10) | **6.3523** |
| p (two-sided) | ≈ 0 |
| Q5−Q1 5d return | 0.0022 |
| Implied biweekly top-K turnover | 6.4x/yr |
| IC high-vol / low-vol regime | 0.0273 / 0.0297 (stable) |

## Incremental / control results (the core question)
- Baseline rank correlations: `log_float_mv` **−0.541**, `low_turn60` **+0.548**, `mom_230_20` −0.366, `vol10` −0.199, `rolling_beta60` −0.145, `ret5` +0.008.
- Cross-sectional OLS residual IC:
  - vs size + industry + beta: **0.02381 (t=9.24)** — strong beyond size/industry/beta.
  - vs **full controls** (low_turn60, vol10, ret5, size, industry): **0.00095 (t=0.48)** — statistically zero.
- Interpretation: ILLIQ20's raw signal is almost entirely **subsumed by low_turn60 and size**.
  Once turnover-rate and size are controlled, the price-impact measure adds ~nothing.
- Horizon check (Trial 2, exp-002): a 60-day window is worse — raw IC 0.01868 (t=4.37) and
  full-control residual IC **−0.0121 (t=−6.59)**, i.e., significantly negative incremental value.

## Head-to-head strategy comparison & turnover attribution (TS-CSNet V2, biweekly Top-50, 2017-2025)

**Head-to-head: ILLIQ20 vs ILLIQ60** (same engine, same direction, only window differs):

| Variant | 0x fee | 1x fee | 2x fee | IR (1x) | Turnover |
|---|---|---|---|---|---|
| **ILLIQ20 (final, bt-001)** | **+1.25%** | **−0.33%** | **−1.88%** | −0.047 | 5.42x/yr |
| ILLIQ60 (head-to-head, bt-003) | +0.03% | −0.84% | −1.70% | −0.095 | 3.01x/yr |

- ILLIQ20 dominates ILLIQ60 at 0x and 1x fees; both are net-negative at 1x.
- **Head-to-head outcome: ILLIQ20 wins at 0x (+1.25% vs +0.03%) and 1x (−0.33% vs −0.84%)
  fees; ILLIQ60 only edges ahead at 2x (−1.70% vs −1.88%) while both are net-negative.
  The 20-day window is the better variant at both factor level (IC 0.0286 vs 0.0187;
  residual IC +0.00095 vs −0.0121) and strategy level.**
- Cost attribution: gross edge is only +1.25%/yr; at 5.42x one-way turnover each 1x of
  round-trip fees consumes ~2.7%/yr net, so the edge is fee-fragile by construction.
- Yearly excess (1x): strong 2022 (+30.8%), 2023 (+7.4%), 2021 (+6.3%); poor 2017 (−9.4%),
  2024 (−13.3%), 2019/2020/2025 negative — no consistent annual edge.
- ExPost_Beta 0.886; diagnostics show 476 delisted-locked events (illiquid names lock up
  exits, a real-world execution risk not fully priced here).

## Sub-period stability (factor level, exp-003)
| Period | RankIC | t(10) |
|---|---|---|
| 2010–2016 | 0.04357 | 7.50 |
| 2017–2021 | 0.01382 | 1.57 |
| 2022–2025 | 0.02080 | 2.18 |

Raw IC weakens after 2016 but stays positive in 2022–2025 — unlike the KB-verified
liquidity-spike falsification (`fk-p05a`) that decayed to −0.0026 post-2021. Annual IC is
negative in 4 of 16 years (2017, 2019, 2024, 2025 ≈ 0/−0.012).

## Verdict
`supports` per the receipt contract (days 3,880 ≥ 100; direction×mean = +0.02859 ≥ 0.01;
p ≤ 0.05) — **raw** predictive power is real. However, the honest overall assessment is
**negative on the two decisive questions**: (1) ILLIQ20 provides **no incremental
predictive power** beyond `log(float_mv)`, `low_turn60`, and PIT `industry_id`
(residual IC 0.00095, t=0.48); (2) the high-illiquidity strategy **does not survive
realistic transaction costs** (−0.33%/yr at 1x, −1.88%/yr at 2x).

## Limitations & falsification attempts
- Falsification attempt 1 (horizon): 60d window — rejected (weaker raw IC, negative residual IC).
- Falsification attempt 2 (cost stress): 0x/1x/2x fee ladder — edge dies at 1x.
- Historical, exposed 2009–2025 CSI500 panel; not a blind out-of-sample test.
- Backtest does not model market impact, which is precisely the cost channel illiquidity
  strategies are most exposed to; real net performance would likely be worse.
- `amount`-denominated Amihud mechanically correlates with turnover-rate and size controls;
  any residual alpha would need a different construction (e.g., change-in-illiquidity rather
  than level), which the KB suggests testing as a stability-oriented next step.

## Deliverables
- `factor.py` — final ILLIQ20 implementation (matches exp-003 sha).
- `notes.md` — pre-registered hypotheses H1–H4, decision rules, trials 1–4 log.
- `claims.json` — mean 0.02859, t10 6.3523, direction +1, verdict `supports`.
- Archived evidence: exp-001/exp-003 (factor), bt-001/bt-003 (strategy head-to-head).
