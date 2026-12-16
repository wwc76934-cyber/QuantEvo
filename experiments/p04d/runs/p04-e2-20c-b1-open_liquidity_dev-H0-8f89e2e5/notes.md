# Research notes — Liquidity Instability Factor (LIQ-INST)

## Hypothesis (pre-registered BEFORE first evaluation)
**H1 (raw factor):** Cross-sectionally, stocks whose daily trading-liquidity (Amihud
illiquidity = |daily return| / traded amount) was *unstable* over the past 20 days
(time-series std of log Amihud, window 20, min 10 obs) earn LOWER five-day forward
returns (open t+1 -> open t+6) than stocks with stable liquidity.

- **Assigned/expected direction: -1** (higher instability -> lower returns -> negative RankIC).
- **Economic narrative:** Unstable liquidity implies (a) higher liquidation-horizon risk for
  institutions (Acharya–Pedersen liquidity-risk premium), (b) adverse selection / informed-
  trading episodes that show up as erratic volume-cost trade-offs, and (c) fragile order
  provision. Investors demand a discount, so high-instability names underperform.
- **Falsifier (stated in advance):** H1 fails if mean daily RankIC >= 0, or if |mean| < 0.01
  with two-sided p > 0.05 (insufficient). A significantly POSITIVE mean IC = "opposes".
  No sign flips after seeing results; a valid negative result will be reported as such.

## H2 (incremental value, pre-registered BEFORE second evaluation)
**H2 (residual factor):** The instability signal retains its negative sign and at least
marginal significance after being orthogonalized cross-sectionally (each day, OLS on
backward-looking controls only) against:
  1. trailing return volatility (std of daily closes returns, 20d) — basic volatility,
  2. reversal (past 5-day close return) — basic reversal,
  3. illiquidity LEVEL (mean log Amihud, 20d) — so we isolate *instability*, not level.
- **Expected direction: -1** (same as H1).
- **Falsifier:** residual mean IC >= 0, or |mean| < 0.01 with p > 0.05. If the raw factor
  works but the residual does not, the signal is subsumed by vol/reversal/illiquidity level
  -> incremental value rejected (valid negative result, no rescue attempts).

## Stability checks (no new hypothesis, descriptive only)
- Annual mean IC 2022 vs 2023 (sign consistency).
- Extreme-signal check: top-instability decile vs bottom decile mean forward returns;
  narrative requires monotone-ish negative tilt concentrated in the extreme top bucket,
  not an artifact of one corner of the distribution.

## Decisions log
- Run 1 (H1 raw): DONE. mean RankIC = -0.02855, NW t = -2.3528, p = 0.0186, 468 days.
  SUPPORTS H1 (negative, |mean|>=0.01, p<=0.05). Annual IC: 2022 -0.0218, 2023 -0.0352
  (sign-consistent). High-vol regime IC -0.0208, low-vol regime IC -0.0339 (both negative).
  Quintile 5d returns monotone-ish down: Q1 -0.0013 ... Q5 -0.00206; Q5-Q1 = -0.00076.
  Correlations with baselines: vol10 +0.29 (expected), ret5 -0.02, amount12 -0.03.
  Top-decile extreme episodes dominated by price_down_vol_down quadrant (34%).
- Run 2 (H2 residual): DONE. mean RankIC = -0.00027, NW t = -0.0318, p = 0.975, 468 days.
  FALSIFIED as pre-registered: signal is subsumed by vol20/ret5/illiquidity-level.
  Overall: H1 directionally supported (raw), H2 incremental value rejected (valid negative).
