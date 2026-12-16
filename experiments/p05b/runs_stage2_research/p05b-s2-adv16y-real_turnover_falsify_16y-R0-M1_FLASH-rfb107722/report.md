# Report — Strategy Falsification & Turnover Control Study (2009–2025 CSI500, Direction +1)

## Question
Short-horizon price/volume reversal and liquidity-instability signals show strong raw RankIC
(~0.03–0.05) but previously failed net of A-share fees due to 17–21x annual turnover. Can signal
smoothing, turnover-penalized blending, or volatility-conditional gating rescue such a signal into a
net-positive biweekly Top50 strategy on TS-CSNet V2 — or does short-horizon alpha rigorously fail?

## Verdict
**Falsification of the short-horizon legs, with a partial rescue of the surviving persistent core.**
Smoothing + turnover-penalized re-weighting cut implied turnover 19.86x → 6.43x (3.1x reduction) and
moved the strategy from deeply negative to ~breakeven (+0.18% ann excess at 1x fee), but no variant
achieved a meaningful net-positive result. The final factor (`factor.py`, V5) is strongly predictive
on the signed receipt yet carries no incremental value beyond known baselines.

## Final factor (receipt exp-006-670ef161, HMAC 80c17ea7…, causality passed, cut 2020-11-25)
`factor = 0.5·rank(−vol10) + 0.5·rank(−turn60)`, composite smoothed 10 days, masked to
`in_csi500==1 & tradable==1`.
- **Mean RankIC 0.0445, Newey-West t(10) = 7.29, p ≈ 0**, days 3880, coverage 99.5%.
- Sub-periods (all positive): 2010–16 **0.0397** (t=5.0) · 2017–21 **0.0438** (t=4.3) · 2022–25 **0.0538** (t=3.5).
- Regimes: low-vol IC 0.0526 vs high-vol IC 0.0346 (defensive tilt works better in calm markets).
- Implied biweekly TopK turnover **7.50x**; biweekly rank autocorr 0.921.

## Strategy & turnover attribution (TS-CSNet V2, 2017–2025, biweekly Top50)
| Variant | 0x fee | 1x fee | 2x fee | Actual turnover |
|---|---|---|---|---|
| V2 lowvol+lowturn, 5d smooth (bt-001) | +2.34% | **+0.16%** | −1.96% | 7.49x |
| V4 + liquidity-stability leg (bt-002) | +2.05% | −0.42% | −2.82% | 8.52x |
| **V5 final, 10d smooth (bt-003)** | +2.05% | **+0.18%** | −1.65% | **6.43x** |

- Measured fee drag ≈ **0.29% per unit annual one-way turnover** (consistent across all three runs).
- V5 yearly excess: strong 2018 (+11.0%), 2022 (+17.1%), 2023 (+10.3%), 2024 (+8.7%); structurally
  negative in bull years 2019 (−8.2%), 2020 (−13.2%), 2025 (−15.1%) — ex-post beta ~0.65 makes the
  book defensive, so it lags in rallies. Max yearly rel-DD −18.9% (2025).

## Why the short-horizon signal cannot be rescued (falsification evidence)
1. **The fast leg adds churn, not edge.** V1 (rev5 smoothed 5d, 50% weight) reached RankIC 0.0428 but
   implied turnover **19.86x** with biweekly autocorr only 0.287; its blend IC was *lower* than the
   persistent-only V2 (0.0463). At ~0.29%/turnover-unit, 19.86x alone costs ~5.8%/yr — mirroring the
   prior KB falsification (17.11x → −8.81% net).
2. **No incremental value.** V1's full-control residual IC (vs lowturn/vol/ret5/size/industry) was
   **−0.00009**; final V5's is +0.0037 (t=1.88, n.s.); corr with the `low_turn60` baseline is 0.94.
   The signal is a repackaging of known low-turnover/low-volatility anomalies.
3. **Volatility-conditional gating adds nothing exploitable.** Causal regime ICs (0.035 high-vol vs
   0.053 low-vol) stay positive in both regimes; gating would only re-weight between already-positive
   persistent legs while the binding constraint is turnover, not regime selection.
4. **Turnover floor vs gross-edge ceiling.** Even maximally persistent signals (biweekly autocorr
   0.92–0.96) floor a biweekly Top50 book at ~5.5–6.4x turnover (~1.6–1.9%/yr fee drag), while the
   gross excess ceiling of this anomaly family is ~2.0–2.3%/yr → net ceiling ≈ +0.2–0.7%/yr, within
   noise. Lengthening windows (V3: vol20/turn120/−mom230_20) cut turnover to 5.52x but dropped IC to
   0.0265 and turned full-control residual IC significantly **negative** (−0.0118, t=−3.78).
5. **Late-sample decay of the original mechanism.** Consistent with KB `fk-p05a`, the
   liquidity-instability mechanism decayed post-2021; the persistent blend's 2025 annual IC is
   −0.001 (V5) and 2025 strategy excess −15.1%.

## Honest limitations
- Historical, exposed 2009–2025 CSI500 panel; not a blind out-of-sample test; backtest does not model
  market impact or delisting recovery.
- "Supports" verdict reflects the raw signed receipt (IC 0.0445, t=7.29, p<1e-4, days 3880); the
  factor is **not** incrementally new — it is a low-turnover packaging of low-vol/low-turnover baselines.
- Fee model is linear per turnover unit; real A-share costs (stamp duty on sells, impact) could be worse.
- Vol-conditional gating was assessed via the receipt's causal regime split rather than a dedicated
  gated variant; a gated build was deprioritized after gating was shown not to address the binding
  turnover constraint.

## Trail
6 evaluate receipts (exp-001…exp-006), 3 backtest receipts (bt-001…bt-003), all HMAC-signed and
archived in `.qe_archive/`. Full decision log in `notes.md`.
