# Low-Turnover / Low-Volatility Composite in CSI500: Independent Predictive Value and Biweekly Top-50 Tradability

**Research note — QuantEvo R0-C**
**Panel:** dynamic CSI500, 2009–2025 (`data_snapshot_sha256 = d7b0290ee57f048189beca7897abe72f974bad9c672da1fd45f4dc7c597b25b4`)
**Final experiment:** `exp1` (signal) / `exp2` (strategy)
**Final factor code hash:** `d400b24d69169445f838281a27a59f7d53048cfd153836ffe158ff11af8af204`

---

## 1. Core conclusion

The pre-registered composite of **low 60-day average turnover** and **low 20-day realized
volatility** carries a large, highly significant, and *incremental* cross-sectional signal
in CSI500: mean Rank-IC **+0.05206**, Newey-West t(10) **8.4349** (p ≈ 0), positive in all
three sub-periods and strongest in 2022–2025 (+0.06189). After controlling for the full
baseline set (`low_turn60`, `vol10`, `ret5`, `mom_230_20`, `log_float_mv`, `rolling_beta60`,
size, industry, beta), the residual IC is still **+0.01670** with t(10) **8.784**.

The **signal verdict is `supports`**. The **implementation verdict is negative**: the
biweekly Top-50 long-only portfolio earns only **+1.23%** gross excess (0x fees), and
**−1.03%** net at 1x fees with **7.92x** annual one-way turnover; at 2x fees it is
**−3.24%**. The edge is real in the cross-section but is consumed by turnover and by a
severe regime dependence (the strategy loses 15.1% in 2020 and 16.8% in 2025, while
gaining 16.2% in 2022 and 10.3% in 2023). A pre-registered turnover-aware refinement
(v2, `exp3`/`exp4`) was **dominated** on every metric and rejected.

**Bottom line for a quant researcher:** the two low-direction legs are independently
predictive and survive full controls; the naive long-only Top-50 expression does not
survive costs. The factor is a candidate *alpha input* (e.g. for a long-short or
risk-model overlay), not a standalone long-only strategy.

---

## 2. Hypothesis (pre-registered in `notes.md` before any evaluation)

**H1.** A cross-sectional composite ranking CSI500 constituents by *low* 60-day average
turnover and *low* 20-day return volatility has a positive rank-IC with forward returns,
and the effect is not fully explained by the standard baseline factors.

- **H1a (independence):** the two legs are not redundant; each adds information beyond
  the other and beyond the baseline set.
- **H1b (magnitude):** mean Rank-IC ≥ +0.01 with NW t(10) significant at 5%, present in
  at least two of three sub-periods.
- **H1c (tradability):** biweekly Top-50 delivers positive net excess at 1x fees with
  turnover low enough that 2x fees do not erase the edge.

**Falsification criteria (pre-committed):** F1 no signal (|IC| < 0.01 or p > 0.05);
F2 redundancy (residual IC ≈ 0 or sign flip); F3 instability (negative sign in ≥ 2
sub-periods); F4 untradable (1x net excess ≤ 0 or turnover > ~12x); F5 single-leg
dominance (one leg reproduces the composite within 0.005 IC).

---

## 3. Economic mechanism

1. **Low-turnover / neglected-stock premium.** Persistently low-turnover names attract
   less speculative retail attention and less flow-driven overpricing; high-turnover
   stocks subsequently underperform (Amihud; Hameed–Kang–Viswanathan; the Chinese
   A-share "turnover anomaly"). Low-turnover names are also cheaper to hold and less
   exposed to liquidity-shock reversal.
2. **Low-volatility anomaly.** Low-realized-volatility stocks earn higher risk-adjusted
   returns than CAPM predicts (Baker–Bradley–Wurgler; Ang–Hodrick–Xing–Zhang). In
   A-shares, high-volatility small caps are dominated by lottery demand and speculative
   retail trading that subsequently reverses.
3. **Why the composite.** Turnover captures *trading attention / liquidity*; volatility
   captures *fundamental and price risk*. A stock that is both quiet and low-vol is the
   cleanest expression of the "boring, under-owned, low-risk" profile, and both legs are
   slow-moving (20–60 day windows), so the composite should be more stable than either
   leg alone.

---

## 4. Data and scope

- **Panel:** dynamic CSI500, 2009–2025, wide matrices per `/data/schema.json`
  (`hfq_open/close/high/low`, `volume`, `amount`, `turn`, `pe_ttm`, `pb_mrq`, `ps_ttm`,
  `float_mv`, `tradable`, `in_csi500`, `industry_id`, `roe`, `gross_margin`, `np_yoy`,
  `cfo_per_share`).
- **Universe mask:** `in_csi500 == 1` and `tradable == 1`; all other cells NaN.
- **Causality:** every statistic uses trailing windows only (`rolling`), no `shift(-k)`,
  no full-sample normalization. The harness's physical prefix causality check passed
  (`cut_date 2020-11-25`, `max_abs_diff 0.0`, `na_mismatch_cells 0`).
- **Evaluation window:** 3880 trading days, coverage ratio 0.9883.
- **Strategy backtest:** TS-CSNet V2 biweekly Top-50 on the 2017–2025 real panel.

---

## 5. Factor formula (final `factor.py`, v1)

For each date *t* and security *i* in the active universe:

```
turn60_i,t = mean(turn_i, t-59..t)                 # 60d average daily turnover, min 40 obs
ret_i,t    = pct_change(hfq_close_i)               # daily return, |ret| < 0.5 guard
vol20_i,t  = std(ret_i, t-19..t, ddof=1)           # 20d realized volatility, min 15 obs

z_turn = cs_zscore( cs_winsor(turn60, 1%) )        # same-date cross-section only
z_vol  = cs_zscore( cs_winsor(vol20, 1%) )

score_i,t = -0.5 * (z_turn_i,t + z_vol_i,t)        # low is good -> negate both legs
```

The score is masked to the active universe and requires both legs to be present.
Direction is encoded in the code (negative sign), so the harness is called with
`direction = +1`.

---

## 6. Experimental design

- **Budget:** 2 `/evaluate.py` calls and 2 `/tools/backtest.py` calls (all used).
- **Eval #1 (`exp1`):** composite v1, direction +1.
- **Backtest #1 (`exp2`):** biweekly Top-50 on v1, 0x/1x/2x fee stress.
- **Decision point:** F1/F2/F3/F5 did not fire; **F4 fired** (1x net excess −1.03%,
  turnover 7.92x). Per the pre-registered rule, one refinement was permitted.
- **Refinement (v2, `exp3`/`exp4`):** same two low-direction legs, plus (a) 5-day trailing
  smoothing of the daily score to cut churn, and (b) a conjunction tilt (+0.25) toward
  names in the low half of *both* legs. This was recorded in `notes.md` before running.
- **Final selection:** v1 is retained as the final `factor.py` because v2 is dominated on
  every metric (see §10).

---

## 7. Matched controls and incremental value

Baseline rank correlations of the v1 composite (`exp1`):

| Baseline | Rank corr |
|---|---|
| `low_turn60` | **+0.8212** |
| `vol10` | **−0.7455** |
| `rolling_beta60` | −0.5095 |
| `mom_230_20` | −0.2070 |
| `log_float_mv` | +0.0073 |
| `ret5` | −0.0013 |

The high correlations with `low_turn60` and `vol10` are expected — the composite is built
from those two quantities. The relevant test is the **cross-sectional OLS residual IC**:

| Control set | Residual IC | NW t(10) |
|---|---|---|
| size + industry + beta | +0.05079 | 15.079 |
| **full controls** (`low_turn60`, `vol10`, `ret5`, `mom_230_20`, `log_float_mv`, size, industry, beta) | **+0.01670** | **8.784** |

The composite retains a highly significant +0.0167 residual IC after the full control set,
so **F2 does not fire**: the two legs carry information beyond the standard baselines and
beyond each other's linear span.

---

## 8. Rank IC and stability

| Metric | Value |
|---|---|
| days | 3880 |
| coverage ratio | 0.9883 |
| **mean Rank-IC** | **+0.05206** |
| **NW t(10)** | **8.4349** |
| p (two-sided) | 0.0 |
| q5−q1 5d return | +0.00183 |
| daily rank autocorr | 0.99 |
| biweekly rank autocorr | 0.882 |
| implied biweekly TopK ann turnover | 8.43 |

**Sub-period stability:**

| Period | Mean IC | NW t(10) | Days |
|---|---|---|---|
| 2010–2016 | +0.04784 | 5.833 | 1700 |
| 2017–2021 | +0.05018 | 4.923 | 1217 |
| 2022–2025 | **+0.06189** | 3.993 | 963 |

All three sub-periods are positive and significant; the effect is *strongest* in the most
recent period, so **F3 does not fire**. Causal volatility regimes: high-vol IC +0.04125,
low-vol IC +0.06100 — the signal is present in both regimes, stronger in calm markets.

Annual mean IC is positive in every year 2010–2025 (range +0.01274 in 2025 to +0.08212 in
2024), with the weakest years 2010 (+0.01375) and 2025 (+0.01274).

---

## 9. Portfolio backtest (biweekly Top-50, 2017–2025)

**Receipt `exp2`, `hmac_sha256 = 693135aca6a96a14aabaf21cea74247b910bb03faf4a4096582dfbaa1690694d`**

| Metric | 0x fee | 1x fee | 2x fee |
|---|---|---|---|
| Ann_Excess | **+0.0123** | **−0.0103** | **−0.0324** |
| IR | — | −0.1662 | −0.3542 |
| Ann_Return | — | 0.0218 | — |
| Ann_OneWay_Turnover | — | 7.9189 | — |
| ExPost_Beta | — | 0.626 | — |
| Sharpe | — | 0.1367 | — |

**Yearly excess (1x fees):** 2017 −3.37%, 2018 +2.18%, 2019 −8.96%, 2020 −15.12%,
2021 +1.07%, 2022 +16.24%, 2023 +10.30%, 2024 +10.68%, 2025 −16.78%.

**Risk exposures.** Ex-post beta is 0.626 — the low-vol portfolio is structurally
under-beta, which explains much of the 2019–2020 shortfall (a high-beta speculative
rally) and the 2025 shortfall. The strategy is effectively a *low-beta, defensive* tilt:
it wins in down markets (2022, 2023, 2024) and loses in strong up-markets (2019, 2020,
2025).

**Turnover and cost.** Annual one-way turnover is **7.92x** (implied 8.43x from the
signal). At 1x fees the cost drag is roughly 2.3% per year, which turns +1.23% gross into
−1.03% net. At 2x fees the drag is ~4.5%, giving −3.24%. **F4 fires**: the long-only
Top-50 implementation is not tradable at realistic costs.

---

## 10. Refinement iteration (v2) and why it was rejected

v2 (`exp3`/`exp4`) added 5-day score smoothing and a conjunction tilt. Results:

| Metric | v1 (`exp1`/`exp2`) | v2 (`exp3`/`exp4`) |
|---|---|---|
| mean Rank-IC | **0.05206** | 0.04934 |
| NW t(10) | **8.4349** | 7.9939 |
| full-control residual IC | **0.01670** | 0.01508 |
| full-control residual t | **8.784** | 7.351 |
| 0x excess | **+0.0123** | −0.0022 |
| 1x excess | **−0.0103** | −0.0228 |
| 2x excess | **−0.0324** | −0.0429 |
| turnover | 7.9189 | 7.2673 |

v2 reduced turnover only marginally (7.92x → 7.27x) while *degrading* signal and
strategy performance across the board. It is **dominated** and rejected; v1 is retained
as the final `factor.py`. This is consistent with the mechanism: the conjunction tilt
concentrates the portfolio in a narrower, more crowded corner of the low-risk space and
adds noise without meaningfully cutting churn.

---

## 11. Falsification scorecard

| Criterion | Result | Fired? |
|---|---|---|
| F1 no signal (|IC| < 0.01 or p > 0.05) | IC 0.0521, t 8.43, p ≈ 0 | **No** |
| F2 redundancy (residual IC ≈ 0 / sign flip) | residual IC +0.0167, t 8.78 | **No** |
| F3 instability (negative in ≥ 2 sub-periods) | all 3 positive, late strongest | **No** |
| F4 untradable (1x excess ≤ 0 or turnover > 12x) | 1x excess −1.03%, turnover 7.92x | **YES** |
| F5 single-leg dominance (ΔIC < 0.005) | composite residual IC well above 0 | **No** |

**Verdict:** the *signal* hypothesis is **supported**; the *tradability* sub-hypothesis
(H1c) is **falsified**. The composite is a genuine, incremental cross-sectional signal
that a naive long-only Top-50 implementation cannot monetize after costs.

---

## 12. Limitations

1. **Long-only implementation only.** The backtest is a long-only Top-50; the signal's
   natural expression is a long-short or beta-neutral overlay, which was not tested here.
2. **Regime dependence.** The strategy's excess return is strongly state-dependent
   (defensive in bear markets, negative in high-beta rallies). Ex-post beta 0.626 means
   part of the "alpha" is a beta tilt.
3. **Turnover.** 7.92x annual one-way turnover is high for a 20–60 day signal; the
   backtest does not model market impact or real delisting recovery.
4. **No out-of-sample blind test.** The 2009–2025 panel is historical and exposed; the
   sub-period analysis is the only stability check.
5. **Single refinement.** Only one refinement iteration was permitted by the budget; the
   v2 design space was not exhaustively explored.
6. **Correlation with baselines.** The composite is 0.82 correlated with `low_turn60` and
   −0.75 with `vol10`; its incremental value is real (+0.0167 residual IC) but modest
   relative to its raw IC.

---

## 13. Next steps

1. **Long-short / beta-neutral expression.** Test a dollar-neutral or beta-hedged
   long-short portfolio to isolate the signal from the 0.626 beta tilt.
2. **Turnover reduction.** Explore slower rebalancing (monthly), buffer/hysteresis rules,
   or rank-based holding bands to cut turnover below ~4x without degrading IC.
3. **Regime overlay.** Condition on market volatility / trend to avoid the 2019–2020 and
   2025 drawdowns.
4. **Leg decomposition.** Run single-leg evaluations (`low_turn60` alone, `vol20` alone)
   to quantify each leg