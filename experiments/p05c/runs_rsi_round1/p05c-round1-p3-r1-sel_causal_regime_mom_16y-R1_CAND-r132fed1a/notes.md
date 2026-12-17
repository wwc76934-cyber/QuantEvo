# Research Notes — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

## Assigned direction: +1 (medium-term skip momentum)
Factor under study: `mom_med = close.shift(20)/close.shift(120) - 1` (20d skip, 100d lookback window ending at t-20).

## Prior knowledge (KB query at step 0)
- `fk-p05a-lowturn-vs-momentum-decomp`: standalone 230_20 skip-momentum IC ≈ 0.0049 (NW t ≈ 0.81) — essentially insignificant standalone on 5d horizon in CSI500 2010–2025.
- `fk-p05b-lowturn-mom-suppression`: skip-mom orthogonality residual t ≈ 4.08 → incremental value exists after controlling low_turn60/size/etc.
- Implication: unconditional medium-term momentum is a weak standalone signal here; the research question is whether a strictly causal 252d market-vol regime gate can concentrate its IC enough to beat the unconditional baseline.

## Pre-registered hypotheses (before any /evaluate.py run)
- H1 (baseline): Unconditional `rank(mom_med)` has small positive 5d RankIC (expected 0.00–0.02, possibly insignificant).
- H2 (regime dependence): Momentum profitability is higher in LOW market-vol regimes (calm/trending) than in HIGH-vol regimes (choppy/reversal-prone), consistent with momentum-crash literature.
- H3 (causal gate): A strictly causal gate — 252d rolling std of equal-weighted market returns, compared to its own trailing 504d rolling median (no full-sample stats, no future shifts) — gated/blended factor beats the unconditional baseline on RankIC and on incremental residual IC.
- H4 (backtest): Regime-gated variant improves TS-CSNet V2 Ann_Excess / IR vs unconditional, without exploding turnover.
- Falsification rule: If causal gating does NOT beat unconditional on RankIC or backtest, report honestly and set verdict accordingly (`insufficient` unless sign evidence is significant).

## Strictly causal regime definition (fixed a priori)
- mkt_ret_t = mean over stocks of daily close-to-close returns among tradable & in_csi500==1 stocks (equal weight).
- vol252_t = rolling std of mkt_ret over past 252 trading days (min_periods 126). Uses data ≤ t only.
- hi_regime_t = vol252_t > rolling_median(vol252, window 504, min_periods 252) — trailing window only, causal.
- No shift(-k), no full-sample medians/quantiles anywhere.

## Experimental log (filled as runs complete)
- [run 1] V0 unconditional baseline — pending
- [run 2] V1 hard gate (mom in low-vol, 0 in high-vol) — pending
- [run 3] V2 blended (mom × w, w=1 low-vol, w=0.35 high-vol) — pending
- decision rationale updated after each signed receipt.

## Model/tool budget plan
24 tool steps total: ~2 used for recon; reserve final 2–3 for deliverable consistency checks. Max ~4 evaluate variants + 2 backtests.
