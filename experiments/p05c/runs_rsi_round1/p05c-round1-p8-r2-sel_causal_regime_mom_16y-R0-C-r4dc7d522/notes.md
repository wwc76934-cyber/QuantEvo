# Research Notes — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**Assigned direction: +1** (medium-term skip-momentum: `mom_100_20 = close.shift(20)/close.shift(120) - 1`).

- **H1 (baseline):** Unconditional `mom_100_20` has weak positive RankIC on the 2009–2025 CSI500 panel.
  KB prior: standalone 230/20 skip-momentum IC ≈ 0.005 (t≈0.81); orthogonalized residual t≈4.08.
  Expectation: mean RankIC in [0.00, 0.02], likely not individually significant at p≤0.05.
- **H2 (regime gating):** Momentum profitability is state-dependent on **strictly causal** rolling 252-day
  market volatility (expanding-trailing classification only — NO full-sample medians/quantiles).
  In CSI500 (reversal-prone mid-caps), I expect momentum to work **better in low-vol regimes**
  and to be flat/negative in high-vol regimes. A binary causal gate (factor = mom in low-vol, 0 in high-vol)
  should raise mean RankIC vs H1.
- **H3 (blended):** A causal blend (regime-conditional weight w_t ∈ [w_min, 1] applied to the momentum
  z-score, w_t decreasing in causal vol regime) retains most of the gate's IC gain while keeping
  coverage/turnover saner than a hard 0/1 gate → better backtest IR net of fees.
- **Falsification stance:** If causal gating does NOT beat the unconditional baseline on RankIC
  (and/or the gated backtest does not beat unconditional net of fees), I will report that honestly
  and set verdict accordingly (`insufficient` unless the unconditional factor itself is significant).

## Strictly causal regime construction (fixed a priori)

1. Per-stock daily return `r_t = close_t/close_{t-1} - 1` (backward-adjusted prices).
2. Equal-weight market return `m_t` = mean of `r_t` over active universe (`in_csi500==1 & tradable==1`).
3. `vol252_t` = rolling std of `m_s`, s ∈ [t-251, t] (min_periods=60). Uses only info ≤ t.
4. Regime label at t: compare `vol252_t` to the **expanding median of vol252 up to t-1**
   (`vol252.shift(1).expanding().median()`), min_periods=60. High-vol if above, else low-vol.
   No future data anywhere; early dates → NaN → factor NaN (clean).

## Variants

- **V1 unconditional:** raw `mom_100_20`, masked to active universe.
- **V2 gated:** `mom_100_20` if low-vol regime else 0.0 (hard gate, still active-universe masked).
- **V3 blended:** `mom_z * w_t`, `w_t = 1.0` low-vol, `w_t = 0.25` high-vol (soft gate).

## Experimental log (filled as runs complete)

| # | file | variant | mean RankIC | t10 | p | decision |
|---|------|---------|-------------|-----|---|----------|
| (pending) | | | | | | |
