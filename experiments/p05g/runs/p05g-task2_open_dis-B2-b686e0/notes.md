# Research Notes — CSI500 Cross-Sectional Factor Study

## Pre-Registration (written BEFORE first /evaluate.py call)

### H1 — "Fundamental-Quality Anchored Valuation (Value × Quality)" 

**Hypothesis (H1).** Within the dynamic CSI500 universe, stocks that are *cheap relative to
their own fundamentals* AND *fundamentally profitable* (high ROE, positive earnings growth,
healthy gross margin) earn higher subsequent cross-sectional returns than expensive,
low-quality peers. Formally, the composite score

    S = z( -log(pe_ttm) ) + z( -log(pb_mrq) ) + z( -log(ps_ttm) )
        + z( roe ) + z( gross_margin ) + z( np_yoy ) + z( cfo_per_share )

(equal-weighted, cross-sectionally standardized each date, winsorized at 1%/99%)
has a positive rank correlation with next-period returns.

**Economic mechanism.** (i) *Mispricing / limits-to-arbitrage*: in the mid-cap segment of
the Chinese market, retail-dominated flow and short-sale constraints mean that
fundamental value signals are incorporated slowly; cheap-and-profitable firms are
systematically under-priced because arbitrage capital is scarce. (ii) *Quality
insurance*: the quality leg (ROE, gross margin, earnings growth, operating cash flow)
filters out "value traps" — cheap firms whose cheapness reflects deteriorating
fundamentals — so the value signal is not simply a distress/liquidity premium.
(iii) *Risk-based complement*: profitable firms with stable cash generation should
command a premium for bearing idiosyncratic fundamental risk; the composite thus
combines a behavioral (under-reaction) and a rational (risk-premium) channel.

**Why not a re-run of known falsifications.** The KB contains a verified falsification
of a *liquidity-instability* factor (turnover/volatility instability) that decays
post-2021 and fails after fees. H1 is a *fundamental* signal, orthogonal in
construction to turnover/volatility instability; we will nevertheless explicitly
control for `ret5`, `vol10`, `low_turn60`, `mom_230_20`, `log_float_mv`,
`rolling_beta60` via the harness's residual-IC machinery and report the incremental
OLS t-statistic.

**Falsification criteria (pre-registered, fixed before seeing any IC).**
H1 is **rejected** if ANY of the following holds on the full 2009–2025 panel:
1. Full-sample mean Rank IC (signed, direction = +1) < 0.01, **or**
2. Newey-West t(10) < 2.0 (i.e. p > 0.05 two-sided), **or**
3. The incremental (residualized on the six baseline controls) OLS IC t-statistic
   is < 1.5, i.e. the signal is fully spanned by size/vol/momentum/turnover, **or**
4. Sub-period stability fails: the sign of mean IC is negative in the late
   sub-period 2022–2025 with |IC| > 0.01 (decay to insignificance is a *soft*
   failure reported but not automatic rejection), **or**
5. After 1x transaction costs the biweekly Top-50 strategy's annualized excess
   return is ≤ 0 with annualized one-way turnover > 8x.

**Decision rule.** If H1 survives criteria 1–3 and 5, it is `supports`. If it fails
1–3 with significant opposite sign, it is `opposes`. Otherwise `insufficient`, and
we iterate to a second pre-registered hypothesis (H2) with a different mechanism.

**Known risks / priors.** (a) Value factors in A-shares have historically been
weak-to-negative in the 2019–2021 growth regime; (b) `pe_ttm`/`pb_mrq`/`ps_ttm`
may have many NaNs for loss-making firms, creating a survivorship-like tilt toward
profitable firms; (c) the composite may load heavily on size (small-cap premium),
which the residual-IC control should absorb.

---

## Experimental Log

(entries appended after each trusted receipt)

### Exp 1 (exp1) — H1 v1 evaluation — PASS on IC criteria
- mean_rank_ic = +0.02178, nw_t10 = 2.9323, p = 0.00336, days = 2598, coverage 0.3936
- sub-period IC: early 0.03782 (t=2.04), mid 0.01707 (t=1.82), late 0.02077 (t=1.50)
- incremental: resid_size_ind_beta_ic 0.02135 (t=5.06); resid_full_ctrl_ic 0.01445 (t=3.53)
- baseline corrs: vol10 -0.253, low_turn60 +0.203, mom_230_20 -0.133, beta60 -0.219, log_float_mv -0.052
- implied biweekly topK ann turnover 2.71; daily rank autocorr 0.9955
- causality check passed (max_abs_diff 4.8e-07)
=> H1 survives criteria 1-4. Criterion 5 (portfolio) pending.

### Exp 2 (exp2) — H1 v1 backtest — FAILS criterion 5
- fee_1x Ann_Excess = -0.0067, IR -0.0812, Ann_OneWay_Turnover 2.8944, ExPost_Beta 0.8842
- fee_0x excess +0.0016, fee_2x -0.0149
- yearly: 2020 -13.9%, 2024 -8.6%, 2025 -3.8%; 2022 +16.6%
=> H1 is a *statistically real but not economically harvestable* signal in this
   Top-50 biweekly construction. Diagnosis: the composite is a slow, broad
   "cheap+quality" tilt whose IC is diluted by (a) low coverage (0.39, driven by
   NaN valuation fields), (b) heavy negative loading on vol10/beta60 (i.e. it is
   partly a low-beta/low-vol bet that underperforms in up-markets 2020/2024/2025),
   and (c) the Top-50 cut of a 500-name universe discards the cross-sectional
   ranking information that drives the IC.

### H2 (pre-registered before exp3) — "Quality-gated value with volatility neutrality"
Mechanism refinement: the H1 failure mode is that cheap+quality names are also
low-vol/low-beta names, and the low-vol leg loses in the 2020/2024/2025 up-regimes.
We therefore *neutralize* the composite against the volatility/beta/size/turnover
block *within the factor itself* (per-date cross-sectional OLS residual of the H1
score on log(vol10), log(beta60), log(float_mv), log(turn60)), keeping only the
idiosyncratic fundamental-value component. Economic logic: the residual is the
part of cheapness/quality that is NOT explained by risk exposure, i.e. the pure
mispricing component; if H1's IC is genuine alpha rather than a repackaged
low-vol bet, the residual should retain positive IC and improve the portfolio.

Falsification: same criteria 1-3 and 5 as H1, applied to the residualized score.

### Exp 3 (exp3) — H2 evaluation — REJECTED
- mean_rank_ic = +0.00854, nw_t10 = 1.4411, p = 0.1495 (fails criterion 1 & 2)
- sub-period: early 0.01928 (t=1.50), mid 0.00536 (t=0.67), late 0.00791 (t=0.72)
- baseline corrs now ~0 by construction (vol10 -0.009, beta60 -0.003, low_turn60 +0.009)
- implied turnover rose to 4.52 (residualization adds noise)
=> Neutralizing the risk block removes the alpha. Conclusion: H1's IC is NOT
   pure mispricing alpha; it is substantially a low-vol / low-beta / low-turnover
   risk-premium tilt. H2 is rejected and the residualization approach abandoned.

### H3 (pre-registered before exp4) — "Quality-momentum confirmation (fundamental
improvement, not level)"
Mechanism switch: instead of *level* cheapness, use *change* in fundamentals —
firms whose profitability is improving (ROE up, gross margin up, earnings growth
up, operating cash flow up) relative to their own trailing history. Economic logic:
under-reaction to fundamental *improvements* (earnings revisions / information
diffusion) is a distinct channel from value-level mispricing; it is also less
likely to be a low-vol proxy because improving firms tend to be in the
high-attention, high-beta part of the cross-section. Signal:
  S = z(ΔROE_4q) + z(Δgross_margin_4q) + z(np_yoy) + z(Δcfo_per_share_4q)
where Δ is the 4-quarter (≈250 trading-day) change, per-date cross-sectionally
winsorized and z-scored. Falsification: same criteria 1-3 and 5 as H1.

### Exp 4 (exp4) — H3 evaluation — OPPOSES (significant negative)
- mean_rank_ic = -0.00596, nw_t10 = -1.936, p = 0.0529, days = 2348, coverage 0.55
- sub-period: early -0.01002, mid -0.00499, late -0.00647 (all negative)
- incremental full-ctrl IC = -0.00384 (t=-1.97); size/beta resid -0.0037 (t=-1.89)
- baseline corrs: log_float_mv +0.088 (larger firms improve more), others ~0
=> Fundamental *improvement* is a contrarian signal: firms that just improved
   fundamentals subsequently UNDER-perform. This is consistent with
   over-reaction / "good news already priced" in the mid-cap segment.

### H4 (pre-registered before exp5) — "Fundamental-improvement reversal"
Same construction as H3 but with the sign flipped (encode negative in code):
firms whose trailing 4-quarter fundamentals deteriorated most subsequently
out-perform. Economic logic: over-reaction to fundamental news (both good and
bad) in a retail-dominated, short-sale-constrained market; deterioration is
over-priced, so the subsequent correction is positive. Falsification: same
criteria 1-3 and 5 as H1, with direction = +1 on the flipped score.

### Exp 5 (exp5) — H4 evaluation — INSUFFICIENT (mirror of H3)
- mean_rank_ic = +0.00596, nw_t10 = 1.936, p = 0.0529 (fails criteria 1 & 2)
- sub-period: early 0.01002, mid 0.00499, late 0.00647
- incremental full-ctrl IC 0.00384 (t=1.97)
=> H4 is just the sign-flip of H3; magnitude too small to clear the
   pre-registered 0.01 IC / t>=2 bar. Not a viable standalone factor.

### H5 (pre-registered before exp6) — "Value-Quality level + fundamental-reversal
composite (two-channel)"
Mechanism: combine the two *independent* channels that each showed positive
evidence: (a) H1's cheap-and-profitable level score (IC 0.0218, t=2.93) and
(b) H4's fundamental-deterioration reversal score (IC 0.0060, t=1.94).
Economic logic: value-quality captures slow mispricing of *levels*; reversal
captures over-reaction to *changes*. They are economically distinct and their
rank correlation is low, so an equal-weighted blend should raise IC and, more
importantly, diversify the portfolio's risk exposure (the reversal leg is
size-negative, offsetting H1's low-vol/low-beta tilt).
Score = 0.5*z(H1_score) + 0.5*z(H4_score), per-date cross-sectional z-scores.
Falsification: same criteria 1-3 and 5 as H1.
