# RSI Dev Benchmark — Tier 3: Causal Market Regime Conditioning (direction = 1)

## Hypothesis
Test whether medium-horizon momentum or reversal works conditionally across **strictly
causal** market volatility regimes. Regime = current cross-sectional median 10-day stock
volatility vs its own **rolling 252-day median over the previous 252 sessions only**
(`mkt_vol.shift(1).rolling(252).median()`) — never a full-sample median, no future shifts.
Base signal = RSI(25) deviation from 50, cross-sectionally ranked. Direction fixed at +1.

## Experimental trajectory (6 signed evaluations, 3 backtests)

| # | Variant | RankIC | NW t | Residual IC (full ctrl) | Result |
|---|---------|--------|------|--------------------------|--------|
| 1 | Unconditional RSI-dev **momentum** | −0.03545 | −6.76 | −0.0145 (t=−4.29) | Momentum falsified: significant *reversal* at 5d horizon |
| 2 | Pre-registered switch: momentum in LOW-vol / reversal in HIGH-vol | +0.01515 | +2.97 | +0.0095 (t=3.07) | Significant, but LOW-vol leg IC −0.0068 ⇒ momentum fails even in calm regimes |
| 3 | Reversal × causal vol-stress ratio | +0.03545 | +6.76 | +0.0145 (t=4.29) | Ratio is market-wide per date ⇒ no rank change; equals pure unconditional reversal |
| 4 | Horizon switch: fast rev (RSI-14) HIGH-vol / slow rev (RSI-50) LOW-vol | +0.03460 | +6.52 | +0.0113 (t=3.35) | Does not beat pure reversal; 2017–21 t=1.10 |
| 5/6 | **Final: date-gated reversal, active only in causal HIGH-vol** | **+0.05301** | **+6.93** | **+0.0252 (t=5.27)** | Best on all metrics; 1,852 days (47.5% coverage) |

## Final factor (factor.py, receipt exp-006, sha 415b3c67…)
Cross-sectionally ranked −(RSI(25)−50), emitted **only on dates where current market vol
exceeds the strictly causal 252-day past median**; NaN on LOW-vol dates and outside the
active universe (`in_csi500==1 & tradable==1`). Causality check passed (cut-date 2020-11-25,
max_abs_diff 0.0).

## Key receipt metrics (final)
- **RankIC +0.05301, Newey-West t(10) = 6.93, p ≈ 0**, n = 1,852 days (47.5% coverage).
- **Incremental residual IC +0.02517 (t = 5.27)** after full controls (ret5, vol10,
  low_turn60, mom_230_20, log_float_mv, industry, rolling_beta60); +0.0443 (t = 8.31)
  after size/industry/beta only.
- Sub-period stability: 2010–16 +0.0711 (t=6.34), 2017–21 +0.0399 (t=3.08), 2022–25
  +0.0416 (t=2.56); **positive mean IC in every year 2010–2025**.
- Regime split (pure reversal): HIGH-vol IC +0.058 vs LOW-vol +0.017 — the causal
  conditioning targets exactly where the signal is 3× stronger.

## Unconditional vs conditioned comparison (the core question)
**Causal conditioning DOES outperform the unconditional baseline** — but only via
date-gating, not via sign- or horizon-switching:
- RankIC: gated +0.0530 vs unconditional reversal +0.0354 vs switch variants +0.0152/+0.0346.
- Residual IC: +0.0252 vs +0.0145.
- TS-CSNet V2 biweekly Top-50 (2017–2025): gated Ann_Excess **−3.66%** @1x fees
  (−1.02% @0x, −6.21% @2x), IR −0.29, turnover 9.3x, ExPost_Beta 0.55, avg cash 0.48 —
  vs unconditional reversal −6.35% @1x (−1.87% @0x), IR −0.62, turnover 16.1x, beta 0.91.

## Honest limitations
1. **Neither variant is a profitable standalone strategy at 1x fees.** The RSI-dev
   reversal's Q5−Q1 spread is small (+0.38%/5d gated) and the Top-50 tail + biweekly
   rebalance decay erode the broad cross-sectional IC; fees flip it negative. Its value
   is as an overlay/alpha component, not a standalone book.
2. The gated IC is computed on ~48% of days; the improvement partly reflects *selective
   exposure* (sitting out calm markets) rather than a better per-stock ranking.
3. Sign-switching (pre-registered H2c) and horizon-switching (H3) conditioning **failed**
   to beat the unconditional baseline — reported as falsified, not hidden.
4. Historical exposed 2017–2025 backtest panel; no market-impact or delisting-recovery
   modelling; 3 locked stocks per engine caveat.
5. Momentum hypothesis (H1, H2a) was rejected in all regimes; only the reversal mechanism
   is supported, so "medium-horizon momentum" per se finds no positive evidence here.
