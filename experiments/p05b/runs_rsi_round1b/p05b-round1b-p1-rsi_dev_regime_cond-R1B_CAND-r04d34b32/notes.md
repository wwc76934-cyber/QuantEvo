# RSI Dev Benchmark — Tier 3: Causal Market Regime Conditioning (direction = +1)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

- **H1 (unconditional baseline):** Medium-horizon momentum (120d skip 20d, `mom_120_20`) has a small positive RankIC on the 5-day forward label in CSI500 2009–2025. Prior KB evidence (`fk-p05a`): `mom_230_20` standalone IC ≈ 0.0049 (t ≈ 0.81) → expect weak/insignificant.
- **H2 (causal regime conditioning, core test):** Momentum works in LOW market-volatility regimes and reverses in HIGH-vol regimes. Conditioning on a **strictly causal** market volatility regime — per-date cross-sectional median of 20d realized stock vol, then a trailing 252-day median of that series (uses ONLY data ≤ t; no full-sample stats) — strictly increases RankIC and residual IC vs. the unconditional baseline.
- **H3 (RSI-dev variant):** RSI(14) deviation from 50 (a bounded momentum/overbought measure) behaves like medium-horizon momentum; causal regime conditioning helps it analogously.
- **Falsification criteria:** If the causal regime-conditioned variant does NOT beat the unconditional baseline on RankIC and OLS-residual IC (after size/industry/beta/low-turn controls), report `insufficient`/honest negative. Direction will NOT be flipped post-hoc.

## Regime definition (strictly causal)

1. `stock_vol_i,t` = std of daily returns of stock i over days t-19..t (trailing window, causal).
2. `mkt_vol_t` = cross-sectional median of `stock_vol_i,t` over the valid universe (in_csi500==1 & tradable==1) at date t.
3. `regime_t` = rolling 252-day median of `mkt_vol` over t-251..t (trailing, causal).
4. High-vol regime at t: `mkt_vol_t > regime_t`. NO full-sample medians/quantiles anywhere.

## Experimental log

| # | Variant (MODE) | Description | RankIC | NW t | Residual IC | Decision |
|---|----------------|-------------|--------|------|-------------|----------|
| 1 | uncond (exp-001-edb4cf61) | mom_120_20 baseline | -0.00161 | -0.28 | size/ind/beta: 0.00235 (t=0.71); full-ctrl: 0.00977 (t=2.83) | flat; regime split supports H2: high_vol IC -0.00495 vs low_vol +0.00116 → proceed to flip |
| 2 | flip (exp-002-9e8eeb55) | mom × (-1 in causal high-vol) | +0.00462 | 0.86 | size/ind/beta: 0.0027 (t=0.86); full-ctrl: 0.00508 (t=1.54) | improved vs baseline, all sub-periods ≥0, but insignificant; turnover 11.48 → try continuous weighting |
| 3 | cont (exp-003-7d319c56) | mom × clip(-vol_gap,-1,1) | +0.00462 | 0.86 | identical to flip | KEY INSIGHT: per-date scalar weight ⇒ RankIC invariant to positive scaling; only sign pattern matters. cont ≡ flip. Stop exploring weight shapes. |
| 4 | rsi_flip (exp-004-a53cf933) | RSI(14)-dev × (-1 in causal high-vol) | +0.01514 | 2.70 (p=0.007) | size/ind/beta: 0.0116 (t=2.68); full-ctrl: 0.0129 (t=3.81) | SIGNIFICANT. high-vol IC +0.0503, low-vol -0.0139 → need unconditional RSI-dev baseline to isolate conditioning effect |
| 5 | rsi_uncond (exp-006-c9471e4c) | RSI(14)-dev alone (no regime) | -0.03951 | -7.07 (p≈0) | full-ctrl: -0.0129 (t=-3.58) | Unconditional RSI momentum significantly NEGATIVE (reversal dominates). Conditioning flips it to +0.0151 (t=2.70) → causal conditioning adds real value vs momentum baseline. Caveat: pure unconditional reversal (-RSI) would be +0.0395 — stronger; conditioning is not the best unconditional signal but matches assigned direction 1. |
| 6 | rsi28_flip (exp-007-2140e4e0) | RSI(28)-dev × (-1 in causal high-vol) | +0.01366 | 2.29 (p=0.022) | full-ctrl: 0.0130 (t=3.46) | weaker IC than RSI(14) flip, lower turnover (15.95). Keep RSI(14). |
| 7 | mix | +mom_120_20 in low-vol, -RSI(14)-dev in high-vol | (pending) |
