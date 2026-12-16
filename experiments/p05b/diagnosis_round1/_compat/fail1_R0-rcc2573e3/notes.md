# RSI Dev Benchmark (Tier 3) — Causal Market-Regime Conditioning — Research Notes

## Assigned direction: +1 (higher factor value ⇒ higher expected 5-day forward return)

## Data / contract facts (from /data/schema.json)
- Real 16y panel: 2009-01-05 → 2025-12-31, 4130 days, 1681 stocks.
- Label (host-side): 5-day open-to-open forward return open[t+6]/open[t+1] - 1.
- Baseline controls in receipt: ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry_id.
- KB prior findings: low_turn60 standalone IC ≈ 0.0407 (t≈7.3) is the strongest known simple signal;
  skip-momentum (230_20) standalone insignificant (IC 0.0049, t 0.81); a full-control residual IC ≥ ~0.02
  is a strong incremental result (prior val/qual study achieved 0.0225, t 7.9).

## Pre-registered hypotheses (written BEFORE first /evaluate.py run)
- **H1 (reversal base):** Medium-horizon RSI-deviation reversal — signal = (50 − RSI21)/50, i.e. oversold
  stocks outperform over the next 5 days — has positive mean RankIC with direction = +1.
  Rationale: 1–3 month equity reversal is well documented in A-shares; RSI21 is a bounded, vol-scaled
  version of medium-horizon reversal (different information from raw ret5 because gains/losses are
  averaged with Wilder smoothing over ~1 month).
- **H2 (momentum counterpart):** Same RSI21 read as momentum (RSI21 − 50) has ≤ 0 IC at the 5-day horizon
  in CSI500 (consistent with KB: skip-momentum standalone t ≈ 0.8). Expect reversal, not momentum.
- **H3 (causal regime conditioning):** Conditioning on a strictly causal market volatility regime
  (per-day cross-sectional median of 20-day stock vols → rolling 252-day median of that series, past
  data only) improves the reversal signal: reversal is stronger in HIGH market-vol regimes
  (overreaction amplification) and weaker/absent in LOW-vol regimes. A conditioned factor that
  (a) keeps reversal ranks but (b) modulates cross-sectional ordering by regime should beat the
  unconditional H1 factor on RankIC and on residual (incremental) IC.
- **H4 (honest falsification test):** If the causal-conditioned variant does NOT beat unconditional H1
  on mean RankIC / t(10) / residual IC, we report that causal conditioning fails and ship the best
  evidenced factor. No post-hoc direction flips.

## Causality design (no lookahead anywhere)
- RSI21: Wilder smoothing (ewm alpha=1/21, adjust=False) of daily gains/losses of hfq_close; uses only
  data up to day t. No shift(-k) anywhere.
- Market vol proxy v_t: cross-sectional median over active universe (in_csi500==1 & tradable==1) of each
  stock's 20-day rolling std of daily returns (past 20 days only).
- Regime threshold m_t: rolling 252-day median (min_periods 126) of v_t — trailing window, past only.
- Regime dummy: HIGH if v_t > m_t else LOW. All inputs known at end of day t.
- Inactive cells (not in CSI500 or not tradable) → NaN.

## Experiment log (filled after each signed receipt)
| # | variant | file | mean RankIC | t10 | p | resid IC (full ctrl) | decision |
|---|---------|------|-------------|-----|---|----------------------|----------|
| E1 | unconditional RSI21 reversal | factor_v1.py | — | — | — | — | pending |
| E2 | unconditional RSI21 momentum | factor_v2.py | — | — | — | — | pending |
| E3 | causal regime-conditioned blend | factor_v3.py | — | — | — | — | pending |
