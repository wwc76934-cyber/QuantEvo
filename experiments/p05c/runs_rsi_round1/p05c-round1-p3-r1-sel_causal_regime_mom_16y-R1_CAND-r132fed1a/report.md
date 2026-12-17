# Report — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

**Assigned direction:** +1 · **Final variant:** V1 hard gate · **Verdict: `insufficient`** (honest negative on standalone significance; gating improves the signal but not enough to clear the 0.01 IC bar)

## 1. Hypothesis
Does medium-term skip momentum `mom_med = close.shift(20)/close.shift(120) − 1` behave differently across **strictly causal** rolling 252-day market-volatility regimes? Pre-registered (notes.md): H1 baseline ≈ 0; H2 momentum works better in LOW-vol regimes; H3 a causal gate beats unconditional on RankIC and residual IC; H4 backtest improvement.

**Causal regime definition (fixed a priori, no lookahead):** equal-weighted mean daily return of valid universe (in_csi500==1 & tradable==1) → `vol252` = rolling 252d std (min_periods 126) → HIGH regime if `vol252 > trailing-504d rolling median of vol252` (min_periods 252). No `shift(-k)`, no full-sample statistics; unknown-regime warm-up days return NaN. Host prefix-causality check passed (cut 2020-11-25, max_abs_diff 0.0) on all runs.

## 2. RankIC results (signed /evaluate.py receipts, 5d horizon, 2009–2025 real panel)

| Variant | Days | Mean RankIC | NW t(10) | p | Resid IC (size/ind/beta) | Resid IC (full ctrl incl. low_turn60, vol10, ret5) |
|---|---|---|---|---|---|---|
| V0 unconditional (exp-001-8fac4ea0) | 3880 | **−0.00161** | −0.28 | 0.776 | 0.00235 (t 0.71) | 0.00977 (**t 2.83**) |
| **V1 hard gate (exp-002-3ded8422, FINAL)** | 2381 | **+0.00527** | 0.77 | 0.439 | 0.00627 (t 1.52) | **0.01573 (t 3.80)** |
| V2 blended 0.35× (exp-003-3ebf58ca) | 3744 | −0.00190 | −0.33 | 0.741 | 0.00238 (t 0.71) | 0.00981 (t 2.78) |

**Regime split (V0):** causal low-vol IC **+0.00116** vs high-vol **−0.00495** → direction consistent with H2 but the gap is small (~0.006).

## 3. Sub-period stability (V1 vs V0)
- V1: 2010–2016 **−0.0125** (t −1.45) · 2017–2021 **+0.0269** (t 2.20) · 2022–2025 **+0.0184** (t 0.98)
- V0: 2010–2016 −0.0154 (t −2.12) · 2017–2021 +0.0208 (t 1.99) · 2022–2025 −0.0054 (t −0.43)
- Gating flips the late period positive and softens the early-period negative, but the early 2010–2016 block stays negative — the vol gate does **not** capture the full regime dependence (momentum's failure there is not purely a market-vol phenomenon).

## 4. Strategy backtest (TS-CSNet V2, biweekly Top-50, 2017–2025 real panel)
| Variant | Ann_Excess 1x | IR | One-way TO | ExPost Beta | 0x | 2x |
|---|---|---|---|---|---|---|
| **V1 hard gate** (bt-001-befca71f) | **+2.16%** | **0.29** | **5.41** | 1.04 | +3.78% | **+0.56%** (IR 0.12) |
| V0 unconditional (bt-002) | **−2.20%** | −0.10 | 7.51 | 1.09 | −0.10% | −4.30% |

Causal gating wins head-to-head on every backtest dimension: +4.4pp excess at 1x fees, ~2.1x lower turnover (5.41 vs 7.51 — dropping high-vol days removes churny names), and it stays positive at 2x fees (+0.56%) where the baseline loses −4.30%. Best years 2020 (+14.5% excess, IR 1.29) and 2018 (+8.0%); worst 2022 (−8.0%).

## 5. Incremental value & controls
V1's full-control residual IC **0.01573 (NW t 3.80)** is the strongest evidence: after orthogonalizing to low_turn60, vol10, ret5, size, industry and 60d beta, the gated momentum retains significant orthogonal information. Baseline correlations (V1): mom_230_20 0.586, log_float_mv 0.276, low_turn60 −0.199, vol10 0.175 — it is a distinct, size-tilted medium-horizon momentum exposure, consistent with KB finding fk-p05b (skip-mom orthogonality t≈4.08).

## 6. Honest conclusion & limitations
- **Causal gating DOES beat the unconditional baseline** on mean IC (−0.0016 → +0.0053), residual IC (t 2.83 → 3.80), and all backtest metrics — H3/H4 supported directionally.
- **But it fails standalone significance** (t 0.77, p 0.44; mean IC 0.0053 < 0.01) → verdict **`insufficient`**, not `supports`. The blended variant (V2, 0.35×) fails to beat V0 and was discarded.
- The gate costs ~38% of evaluated days (3880→2381) and its improvement partially reflects exclusion of the negative-IC 2010–2016 high-vol block; the evaluator's own regime labels only partially coincide with the gate.
- Backtest covers exposed 2017–2025 history only, no market-impact modeling; ExPost Beta ~1.04 means the excess is not a low-beta artifact, but 2x-fee excess (+0.56%) is economically marginal.
- V2 backtest not run (budget exhausted after V2's IC failure); KB prior fk-p05a shows standalone skip-mom IC ≈0.005 (t 0.81), matching our V1 magnitude — the regime gate concentrates rather than creates the edge.
