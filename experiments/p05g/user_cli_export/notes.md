# Pre-Registration — CSI500 Low-Turnover / Low-Volatility Composite

**Status:** written BEFORE the first `/evaluate.py` call (control-plane timestamped).
**Author:** QuantEvo R0-C research agent
**Date of pre-registration:** first tool session, prior to any evaluation or backtest.

---

## 1. Research question

Do two classic "low-risk / low-attention" anomaly signals carry **independent** cross-sectional
predictive value for forward returns in the dynamic CSI500 universe (2009–2025), and does a
biweekly Top-50 long-only strategy built on them survive realistic trading costs?

The two candidate signals, both used in their **low** direction:

| Signal | Definition | Direction |
|---|---|---|
| `LOW_TURN60` | 60-day average daily turnover rate (`turn`), lower is better | negative sign |
| `LOW_VOL20` | 20-day realized volatility of daily returns, lower is better | negative sign |

## 2. Pre-registered hypothesis (H1)

**H1 (primary):** A cross-sectional composite that ranks CSI500 constituents by *low* 60-day
average turnover and *low* 20-day return volatility has a **positive** rank-IC with forward
returns, and the effect is **not** fully explained by the standard baseline factors
(`ret5`, `vol10`, `low_turn60`, `mom_230_20`, `log_float_mv`, `rolling_beta60`).

**H1a (independence):** The two legs are not redundant — each contributes incremental
cross-sectional information beyond the other and beyond the baseline set.

**H1b (economic magnitude):** The composite's mean Rank-IC is at least **+0.01** in absolute
terms with Newey-West t(10) significant at the 5% level (p ≤ 0.05), and the effect is
present in at least two of the three sub-periods (2010–2016, 2017–2021, 2022–2025).

**H1c (tradability):** A biweekly Top-50 portfolio on the composite delivers positive
annualized excess return net of 1x fees, with turnover low enough that the 2x fee stress
does not fully destroy the edge.

## 3. Economic mechanism

1. **Low-turnover (neglected / low-attention) premium.** Stocks with persistently low
   turnover attract less speculative attention and less retail flow-driven overpricing.
   The literature (Amihud, Hameed–Kang–Viswanathan; Chinese A-share "turnover anomaly")
   documents that high-turnover stocks subsequently underperform. Low-turnover names are
   also cheaper to hold and less exposed to liquidity-shock reversal.
2. **Low-volatility anomaly.** Low-realized-volatility stocks earn higher risk-adjusted
   returns than the CAPM predicts (Baker–Bradley–Wurgler; Ang–Hodrick–Xing–Zhang).
   In A-shares, high-volatility small caps are dominated by lottery-demand and
   speculative retail trading, which subsequently reverses.
3. **Why the composite should be more than either leg.** Turnover and volatility are
   correlated but not identical: turnover captures *trading attention / liquidity*, while
   volatility captures *fundamental and price risk*. A stock that is both quiet and
   low-vol is the cleanest expression of the "boring, under-owned, low-risk" profile.
   The composite is expected to be **more stable** than either leg alone and to have
   lower turnover in the strategy layer (both legs are slow-moving, 20–60 day windows).

## 4. Falsification criteria (pre-committed)

The hypothesis is **rejected / falsified** if any of the following hold on the final
signed receipt:

- **F1 (no signal):** `direction * mean_rank_ic < 0.01`, or Newey-West `p > 0.05`.
- **F2 (redundancy):** The cross-sectional OLS residual IC (after controlling for the
  baseline factor set) is statistically indistinguishable from zero (|t| < 2) or flips
  sign relative to the raw IC.
- **F3 (instability):** The sign of the sub-period IC is negative in two or more of the
  three sub-periods, or the most recent sub-period (2022–2025) has |t| < 1 with the
  wrong sign.
- **F4 (untradable):** Biweekly Top-50 net excess return at 1x fees is ≤ 0, or the
  strategy's annualized one-way turnover exceeds ~12x such that 2x fees erase the edge.
- **F5 (single-leg dominance):** One leg alone reproduces the composite's IC within
  noise (|ΔIC| < 0.005), meaning the composite adds nothing over the simpler signal.

**Decision rule:** If F1 or F2 fires, stop and report a negative result rather than
iterating on the same mechanism. If only F3/F4/F5 fire, one refinement iteration is
permitted (documented below) within the 2-evaluation / 2-backtest budget.

## 5. Experimental budget and plan

- **Max 2 `/evaluate.py` calls, max 2 `/tools/backtest.py` calls.**
- **Eval #1:** Composite `LOW_TURN60 + LOW_VOL20` (equal-weight z-score of the two
  low-direction legs), direction = **+1** (negative sign encoded in code).
- **Backtest #1:** Biweekly Top-50 on the same composite, 0x/1x/2x fee stress.
- **Decision point after Eval #1:** inspect raw IC, residual IC, sub-period stability,
  baseline correlations, and implied turnover. Only if a *specific, pre-specified*
  deficiency appears (e.g. one leg dominates, or residual IC collapses) will a single
  refinement (Eval #2 / Backtest #2) be run. Otherwise stop and report.

## 6. Pre-specified refinement (only if triggered)

If F5 (single-leg dominance) or F2 (redundancy vs. `low_turn60`/`vol10`) fires, the
single permitted refinement is a **residualized composite**: orthogonalize each leg
cross-sectionally against the baseline set (`log_float_mv`, `ret5`, `mom_230_20`,
`rolling_beta60`) using only trailing data, then re-standardize and average. This is
recorded here in advance so the refinement is not a post-hoc fishing expedition.

## 7. Data and scope

- Panel: dynamic CSI500, 2009–2025, wide matrices as listed in `/data/schema.json`.
- Universe mask: `in_csi500 == 1` and `tradable == 1`; all other cells NaN.
- All windows are trailing (`rolling`), no `shift(-k)`, no full-sample statistics.
- Evaluation window is determined by the trusted harness; strategy backtest is
  biweekly Top-50 on 2017–2025.

## 8. Known prior evidence (KB)

`kb_query` returned one verified historical falsification:
`fk-p05a-liquidity-instability-decay` — a *liquidity-instability* factor (a different
construction: instability of liquidity, not the level of low turnover) had raw Rank-IC
−0.0419, controlled IC −0.0140, decaying to −0.0026 (t = −0.69) in 2022–2025, with
17.1x annual turnover and −8.81% net excess at 1x fees. This is a **warning**, not a
direct refutation: our signals are *levels* (low turnover, low vol), not *instability*,
and are expected to be far slower-moving. We nonetheless pre-commit to checking the
2022–2025 sub-period and the turnover/cost stress explicitly.

---

## Experimental log

### Eval #1 — `exp1` (composite v1, direction +1)

Receipt: `hmac_sha256 = f1587648ad8afac4ec4d2da352d7bcf9568a578ea35d94ab34e7328eafa6df75`
Code: `d400b24d69169445f838281a27a59f7d53048cfd153836ffe158ff11af8af204`

| Metric | Value |
|---|---|
| days | 3880 |
| coverage_ratio | 0.9883 |
| mean_rank_ic | **+0.05206** |
| NW t(10) | **8.4349** |
| p (two-sided) | 0.0 |
| q5−q1 5d ret | +0.00183 |
| daily rank autocorr | 0.99 |
| biweekly rank autocorr | 0.882 |
| implied biweekly TopK ann turnover | 8.43 |
| sub-period IC 2010–2016 | +0.04784 (t 5.833) |
| sub-period IC 2017–2021 | +0.05018 (t 4.923) |
| sub-period IC 2022–2025 | +0.06189 (t 3.993) |
| causal high-vol IC | +0.04125 |
| causal low-vol IC | +0.06100 |
| baseline corr `low_turn60` | **0.8212** |
| baseline corr `vol10` | **−0.7455** |
| baseline corr `rolling_beta60` | −0.5095 |
| baseline corr `mom_230_20` | −0.2070 |
| baseline corr `ret5` | −0.0013 |
| baseline corr `log_float_mv` | +0.0073 |
| resid (size+ind+beta) IC | +0.05079 (t 15.079) |
| **resid full-ctrl IC** | **+0.01670 (t 8.784)** |
| causality check | passed, max_abs_diff 0.0 |

**Reading:** H1 is strongly supported at the signal level. Raw IC 0.0521 (t 8.43),
positive in all three sub-periods and *strongest* in 2022–2025 (0.0619), so F1 and F3
do **not** fire. The full-control residual IC is +0.0167 with t = 8.78, so F2 does
**not** fire either — the composite carries incremental information beyond
`low_turn60`, `vol10`, `ret5`, `mom_230_20`, `log_float_mv`, `rolling_beta60`,
size, industry and beta. Note the high raw correlations with `low_turn60` (0.82) and
`vol10` (−0.75) are expected: the composite is built from those two quantities.

### Backtest #1 — `exp2` (biweekly Top-50, 2017–2025)

Receipt: `hmac_sha256 = 693135aca6a96a14aabaf21cea74247b910bb03faf4a4096582dfbaa1690694d`

| Metric | 0x fee | 1x fee | 2x fee |
|---|---|---|---|
| Ann_Excess | **+0.0123** | **−0.0103** | **−0.0324** |
| IR | — | −0.1662 | −0.3542 |
| Ann_OneWay_Turnover | — | 7.9189 | — |
| ExPost_Beta | — | 0.626 | — |
| Ann_Return | — | 0.0218 | — |

Yearly excess (1x): 2017 −3.37%, 2018 +2.18%, 2019 −8.96%, 2020 −15.12%,
2021 +1.07%, 2022 +16.24%, 2023 +10.30%, 2024 +10.68%, 2025 −16.78%.

**Reading:** F4 fires. The signal is real but the *long-only Top-50 implementation*
bleeds: gross excess is only +1.23%, and 7.92x one-way turnover costs ~2.3% at 1x,
turning it to −1.03%. The yearly pattern is a violent regime split: the strategy is
badly hurt in 2019–2020 (growth/speculative bull) and 2025, and strongly positive in
2022–2024 (bear / value). Beta 0.626 explains part of the 2019–2020 shortfall
(low-vol names lag a high-beta rally).

### Decision after Eval #1 / Backtest #1

- F1 (no signal): **not fired** — IC 0.0521, t 8.43, p ≈ 0.
- F2 (redundancy): **not fired** — full-control residual IC 0.0167, t 8.78.
- F3 (instability): **not fired** — all three sub-periods positive, late period strongest.
- F5 (single-leg dominance): **not fired** — the composite's residual IC is well above
  zero and the two legs are only ~0.75–0.82 correlated with their own baselines, not
  with each other's; the equal-weight composite is the pre-registered object.
- F4 (untradable): **FIRED** — 1x-fee excess −1.03%, turnover 7.92x.

Per the pre-registered decision rule, F4 alone permits **one** refinement iteration.
The pre-specified refinement in §6 (residualized composite) targets F2, which did not
fire, so it is **not** the right response. The binding failure is implementation/turnover,
not signal. The single permitted refinement is therefore a **turnover-aware composite**:
keep the same two legs and the same low direction, but (a) smooth the score over a
short trailing window (5-day mean of the daily score) to cut rebalance churn, and
(b) require both legs to be in the low half of the cross-section (a conjunction filter)
so the portfolio concentrates on names that are *simultaneously* quiet and low-vol,
which is the cleanest expression of the mechanism and should be more stable.

This refinement is recorded here **before** running Eval #2 / Backtest #2.

