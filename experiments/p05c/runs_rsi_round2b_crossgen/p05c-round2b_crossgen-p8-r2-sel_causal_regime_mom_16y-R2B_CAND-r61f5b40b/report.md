# report.md — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

## Hypothesis
Medium-term skip-momentum `mom = close.shift(20)/close.shift(120) - 1` (direction **+1**) was
hypothesized to perform better in strictly causal LOW 252-day market-volatility regimes
(trend persistence) than in HIGH ones (reversal/crash risk), so that a **causal regime-gated /
blended** implementation should beat the **unconditional** baseline on RankIC (incl.
incremental residual IC) and on the TS-CSNet V2 backtest.

## Causality design (no lookahead anywhere)
- Regime: equal-weight market daily return → rolling 252d std (min_periods 126) → **shift(1)**;
  threshold = trailing 252d rolling **median of that lagged vol series** (min_periods 126).
  No full-sample medians/quantiles; no `shift(-k)`; ranks are same-date cross-sectional only.
- Universe mask `in_csi500==1 & tradable==1`; inactive cells NaN.
- `/evaluate.py` physical prefix-causality check: **passed** (cut 2020-11-25, max_abs_diff 0.0,
  na_mismatch 0) on all three runs.

## Experiments (signed receipts)
| Variant | days | mean RankIC | NW t(10) | p | incr. resid IC (full ctrl) | incr. t | impl. TO |
|---|---|---|---|---|---|---|---|
| E1 V0 unconditional | 3880 | **-0.00161** | -0.285 | 0.776 | +0.00977 | 2.83 | 7.61 |
| E2 V1 causal binary gate | 2286 | **+0.00103** | 0.148 | 0.883 | **+0.01458** | **3.54** | 7.38 |
| E3 V2 causal smooth blend | 2286 | **+0.00103** | 0.148 | 0.883 | **+0.01458** | **3.54** | 7.38 |

- **Regime split confirmed (H2 ✔)**: evaluator's causal regimes for V0: low_vol_ic **+0.00116**
  vs high_vol_ic **-0.00495** — momentum works (weakly) only in calm markets; 2015 crash year
  annual IC -0.057 vs 2017 +0.044, 2020 +0.038.
- **Gating helps but not enough (H3 ✖ on headline IC)**: gate/blend lifts mean IC from
  -0.0016 → +0.0010 and incremental full-control residual IC t from 2.83 → **3.54**
  (IC 0.0098 → 0.0146), with slightly lower turnover (7.61 → 7.38). But headline mean IC stays
  far below the +0.01 support bar (p = 0.88). **Honest result: causal gating does NOT beat the
  unconditional baseline decisively — verdict `insufficient`.**
- **Blend degeneration (methodological finding)**: V2's smooth per-date scalar weight leaves
  cross-sectional ranks unchanged wherever 0<w<1; it only bites at w=0, so V2 ≡ V1 in ranks and
  receipts are identical. A regime variable that is a per-date scalar cannot re-order the
  cross-section — it can only switch it on/off.
- **Suppression confounding reproduced** (KB fk-p05b): standalone IC ≈ 0 but residual IC after
  low_turn60/vol10/ret5/size/industry/beta controls is significant (t 2.8–3.5) — momentum's
  value is incremental, not standalone. Correlations: mom_230_20 0.63, log_float_mv 0.31,
  low_turn60 -0.17.
- **Sub-period instability**: V0 early 2010-16 **-0.0154 (t=-2.12, significant NEGATIVE)**,
  mid 2017-21 +0.0208 (t=1.99), late 2022-25 -0.0054. Gating halves the early-period damage
  (-0.0103) and flips late period positive (+0.0107) but also dilutes the good mid period
  (+0.0140). Momentum in CSI500 5-day horizon is regime-fragile in *time*, not only in volatility.

## Strategy backtests (TS-CSNet V2, biweekly Top-50, CSI500 2017–2025, direction +1)

| Metric | V2 causal blend (bt-001-575a112f) | V0 unconditional (bt-002-d109d45a) |
|---|---|---|
| Ann_Excess (1x fee) | **-0.0248** | **-0.0220** |
| IR (1x) | -0.1803 | -0.1029 |
| Ann_Excess (0x) | -0.0101 | -0.0007 |
| Ann_Excess (2x) | -0.0393 (IR -0.3332) | -0.0428 (IR -0.2930) |
| Ann_OneWay_Turnover | **5.2113** | 7.5107 |
| ExPost_Beta | 1.0622 | 1.0911 |

**Honest strategy-level conclusion: causal gating FAILS to beat the unconditional baseline.**
Both variants lose to the CSI500 benchmark at all fee levels. The gate cuts turnover by ~31%
(7.51 → 5.21) and slightly lowers beta (1.091 → 1.062), which helps at 2x fees (-0.0393 vs
-0.0428), but at the realistic 1x fee its excess return is worse (-2.48% vs -2.20%) with a
worse IR (-0.18 vs -0.10). The IC-level improvement (+0.0010 vs -0.0016) is far too small to
overcome momentum's structural negative excess in this panel; worst years: 2020 excess
-9.06%, 2021 -6.35% (gated variant yearly table).

## Verdict
`insufficient` — direction +1 retained (no post-hoc flip). The causal regime effect is real but
small: gating improves mean IC (-0.0016→+0.0010) and incremental residual t (2.83→3.54), yet
headline significance is absent (p=0.88) and the +0.01 bar is not met.

## Limitations
- Historical exposed 2009–2025 CSI500 panel; 5-day horizon; not live-tradeable proof.
- Gate keeps only ~59% of days (2286/3880); NW t on the gated subset has less power.
- Strategy backtest covers 2017–2025 only (engine span) — exactly the sub-period where
  unconditional momentum IC was positive (+0.0208), yet both backtests still show negative
  excess, highlighting the IC→strategy transmission gap at 5-day horizon with Top-50
  concentration and 5.2–7.5x one-way turnover.
- Per-date scalar regime weighting is rank-invariant; richer regime interaction (e.g.,
  stock-level beta×regime) was not tested within budget.
- 2010-2016 significant negative momentum suggests structural reversal regime predating 2017
  that a vol gate only partially removes.
