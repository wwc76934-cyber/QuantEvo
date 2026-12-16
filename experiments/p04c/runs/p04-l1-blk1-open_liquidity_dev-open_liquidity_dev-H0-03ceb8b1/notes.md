# Pre-registration (written BEFORE any evaluation run)

## Factor: LIS — Liquidity Instability Shock (incremental form)

**Construction** (per instrument, daily, no imputation):
1. `la = ln(amount)`; `dla = la.diff()` (day-over-day change in traded value).
2. `s5` = mean of |dla| over last 5 days; `s60` = mean of |dla| over last 60 days.
3. Raw instability `LIS_raw = s5 / (s60 + 0.25)` — a burst of liquidity churn
   relative to the stock's own norm (scale-free, self-referenced).
4. Incremental form: cross-sectional ranks of LIS_raw are residualized each day
   (OLS with intercept) against two basic controls:
   - volatility: std of daily hfq_close returns over last 5 days
   - reversal: past 5-day return (close_t / close_{t-5} - 1)
   The delivered factor is the residual rank. A significant IC of the residual
   is exactly "incremental value relative to basic volatility/reversal".

## Hypothesis
Stocks experiencing an abnormal burst of instability in trading liquidity
(sudden churn in traded value relative to their norm), beyond what is
explained by recent price volatility or reversal, tend to be under
distribution/attention-driven pressure (e.g., liquidity provision being
withdrawn, informed trading, position unwinds) and therefore underperform.

## Expected sign
-1 (assigned). Higher LIS residual => LOWER 5-day forward return
(open_{t+6}/open_{t+1} - 1). Daily cross-sectional RankIC mean < 0.

## Falsifier (pre-specified)
The hypothesis is falsified if the daily RankIC mean of the residual factor is
positive, or if |mean| < 0.01 / p > 0.05 / days < 100 (insufficient evidence).
No sign flips after seeing results; a null or positive result will be reported
as such.

## Stability requirement
Signal should not be an artifact of a single year: annual mean IC should be
same-sign in both 2022 and 2023 (2022 = bear/high-vol regime, 2023 = mixed).

## Extreme-signal narrative check
Top-decile LIS residual = stocks with sudden, abnormal churn in traded value
not explained by price vol — economically these are names where the liquidity
provider base is shifting abruptly; narrative predicts the negative IC is
concentrated in this extreme (monotone-ish decay toward the bottom decile,
where churn is quiet). Verification is constrained because the harness
withholds raw row output; only signed aggregate statistics from the trusted
CLI are observable.

---

## Post-evaluation outcome (recorded after runs; hypothesis/sign/falsifier above were fixed beforehand)
- exp-001 (residual LIS): mean RankIC +0.00088, t10 0.1412, p 0.888, days 438.
  Falsifier triggered (|mean| < 0.01, p > 0.05). Annual ICs flip sign
  (2022 −0.005 / 2023 +0.0059); regime ICs flip (high-vol −0.0032 / low-vol +0.0049).
  Verdict: **insufficient** — no sign flip applied.
- exp-002 (raw LIS diagnostic attempt): returned identical statistics; treated
  as inconclusive/cached.
