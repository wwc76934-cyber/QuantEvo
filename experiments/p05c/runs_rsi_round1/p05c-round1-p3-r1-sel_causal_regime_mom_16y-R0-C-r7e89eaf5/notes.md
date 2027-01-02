# Research Notes — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

## Pre-registered hypotheses (before any /evaluate.py run)

**Signal under study:** medium-term skip-momentum `mom_20_120 = close.shift(20) / close.shift(120) - 1`, direction **+1**.

**Regime variable (strictly causal):** market volatility `mvol252(t)` = rolling std (252d) of the equal-weight mean of daily market returns `r_mkt(t)`, computed from `hfq_close` past data only. Regime classification at date t uses ONLY information available at t:
- expanding median of `mvol252` up to and including t (no full-sample quantiles),
- no `shift(-k)`, no future dates anywhere.

**H1 (primary):** Medium-term skip-momentum has positive but weak unconditional RankIC in CSI500 2009–2025 (KB prior: 230/20 skip-mom IC≈0.005, t≈0.81; orthogonal residual t≈4.08 vs low_turn60). Expected unconditional IC in [0.00, 0.02].

**H2 (regime dependence):** Momentum performance is regime-dependent: positive RankIC concentrated in LOW-causal-vol regimes (momentum-crash literature: high market vol → momentum reversals/crashes). Prediction: low-vol-gated variant has higher mean RankIC than unconditional, at cost of lower coverage (fewer days/stocks).

**H3 (blending):** A continuous causal blend `mom * w(vol)` with w∈[0,1] decreasing in causal vol regime retains coverage while improving IC-per-day vs unconditional; blended should beat hard gating on t-stat because hard gating halves the sample.

**H4 (honest-falsification):** If causal gating does NOT beat the unconditional baseline on RankIC (mean and t10) AND on TS-CSNet V2 backtest (Ann_Excess / IR at 1x fees), we report `insufficient`/negative honestly and keep the unconditional variant as final factor.

**Decision rule (pre-registered):** Final factor = variant with best (mean RankIC, NW t10) subject to: days ≥ 100, no causality flags, and backtest Ann_Excess(1x) not worse than unconditional by >1%. Verdict per claims.json contract.

## Experimental log

| # | variant | file | prediction | receipt summary |
|---|---------|------|-----------|-----------------|
| E1 | V0 unconditional mom_20_120 | factor_v0.py | IC 0.00–0.02 | pending |
| E2 | V1 hard gate: mom if mvol252 ≤ causal expanding median, else NaN | factor_v1.py | higher IC, fewer days | pending |
| E3 | V2 continuous blend: mom * w, w = 1 − causal vol percentile (expanding rank) | factor_v2.py | IC ≥ V0, full days | pending |
| E4 | V3 blend incl. high-vol reversal leg (exploratory) | factor_v3.py | only if E2/E3 positive | pending |

Backtests planned: unconditional vs best gated/blended variant (TS-CSNet V2 biweekly Top-50, 0x/1x/2x fees).

## Decision rationale
(to be filled after each receipt)

## Results & decision rationale (filled after receipts)

- **E1 V0 (exp-001)**: days 3880, IC −0.00161, t −0.285, p 0.776. Causal regimes: low-vol +0.00116 vs high-vol −0.00495 (direction as predicted in H2, magnitude negligible). Incremental full-control residual IC 0.00977 (t 2.829). Sub-periods flip sign (2010–16 −0.0154, 2017–21 +0.0208, 2022–25 −0.0054). H1 confirmed in the "weak" sense; H2 directionally consistent but tiny.
- **E2 first attempt failed**: `DataFrame & Series` / `DataFrame * Series` align the Series on columns (stock ids), not dates → all-NaN ("0 valid cross-sections"). Fixed with explicit numpy row broadcasting. Lesson recorded.
- **E2 V1 (exp-002)**: days 3071, IC +0.00192, t 0.295, p 0.768. Incremental residual IC 0.01125 (t 2.858). Gating flips the sign from −0.0016 to +0.0019 but remains far from significance; ~800 IC-days lost.
- **E3 V2 (exp-003)**: statistically identical to V0 (IC −0.00161, t −0.285). Root cause identified: a per-day scalar weight preserves cross-sectional rank order, so RankIC is invariant to market-level blending. H3 as formulated is mathematically void for RankIC; blending can only matter for portfolio weights/backtest.
- **V3 (sign-flip) skipped** per pre-registration ("only if E2/E3 positive") — E2 was ~0.
- **Backtests (TS-CSNet V2, biweekly Top-50, 2017–2025)**: V1 gated: Ann_Excess 0x/1x/2x = −1.97%/−3.70%/−5.39%, IR −0.24, turnover 6.13, beta 0.85. V0 unconditional: −0.07%/−2.20%/−4.28%, IR −0.10, turnover 7.51, beta 1.09. **Causal gating fails to beat unconditional on the backtest at every fee level** despite better IC and lower turnover; both are negative-excess standalone strategies.
- **Decision**: pre-registered rule (best IC subject to backtest not worse by >1% at 1x) → V1 violates the backtest condition → **final `factor.py` = V0 unconditional**, receipt exp-001 (mean −0.00161, t10 −0.2848). `claims.json` verdict: **insufficient**. This is the honest negative outcome anticipated in H4: strictly causal market-vol gating does not rescue medium-term skip-momentum on this panel.
