# report.md — LIQ-INST (liquidity-flow instability factor)

## Hypothesis (pre-registered in notes.md before any evaluation)
Erratic day-to-day trading liquidity — swings in dollar volume not explained by a stock's
price volatility or recent return — signals attention-driven, non-fundamental trading and
adverse-selection/forced-selling risk. Such stocks should earn **lower** 5-day forward returns.
- Expected sign: negative daily RankIC (assigned direction **-1**). No sign flips permitted or performed.
- Falsifier: days>=100, |mean IC|>=0.01, p<=0.05 with **positive** sign.

## Factor construction (factor.py)
1. `instab = mean(|Δ log(amount)|, 5d, min_periods=3)` — raw liquidity-flow instability.
2. Controls: `vol20` (20d std of daily returns), `rev5` (past 5-day return).
3. Each day, cross-sectional OLS of `instab` on [1, vol20, rev5] (n>=60 required); the **residual**
   is the factor, so it is orthogonal (in cross-section) to basic volatility and reversal —
   this is the incremental-value test built into the signal itself.
4. Winsorize residuals at 0.5/99.5% within day (rank-preserving). No imputation anywhere;
   NaN wherever inputs are missing/inactive. Output axes exactly match input frames.

## Result (evaluate.py, run 1 — the only archived run; trials=1)
| stat | value |
|---|---|
| days | 468 |
| mean daily RankIC | **-0.01222** |
| Newey-West t (lag 10) | **-2.3315** |
| two-sided p | **0.0197** |
| annual mean IC | 2022: -0.0185, 2023: -0.0060 |

**Verdict: supports** (all three gates met, sign matches assigned -1).

## Stability across regimes / years
- **Years:** negative in both 2022 (-0.0185) and 2023 (-0.0060); weaker in 2023 but same sign — no year drives the result alone.
- **Volatility regimes:** high-vol days mean IC -0.0180 vs low-vol days -0.0057. Sign-consistent in both; stronger exactly when liquidity stress should matter most, matching the economic narrative.
- **Baseline correlations:** factor correlates 0.13 with vol10, 0.11 with amount12, 0.02 with ret5 — related to but distinct from basic volatility/liquidity-level signals; residualization removes the shared component before evaluation.

## Extreme signals vs narrative
- Quintile 5d returns are lowest in Q5 (-0.00187) vs Q1 (-0.00136), Q5–Q1 spread -0.00051/day; the most erratic-liquidity names underperform, as hypothesized (spread modest, not monotone across middle quintiles).
- Top-decile instability cells are dominated by the **price-up + volume-up** quadrant (38.6%, vs 13.2% price-up/volume-down) — i.e., extreme instability typically arrives with attention/momentum bursts in volume. This is consistent with the narrative that erratic liquidity reflects attention-driven non-fundamental trading that subsequently reverses, rather than calm liquidation.

## Incremental value vs basic volatility/reversal
The evaluated signal is the residual after removing vol20 and rev5 cross-sectionally each day,
so its significant negative IC is by construction *not* explained by 20d volatility or 5d
reversal. Raw instability alone would conflate these; the residual keeps the liquidity-specific
component, which still predicts at |IC|≈0.012 with t≈-2.33.

## Limitations
- Exploratory evidence only; no performance claims. Single panel (CSI500 members, 2022–2023), one specification; no transaction-cost or turnover analysis.
- 2023 IC is much weaker (-0.006) than 2022 (-0.0185); the aggregate result leans on 2022. A longer sample is needed to confirm persistence.
- Residualization uses OLS on ranks-adjacent levels; alternative controls (e.g., vol10, amount level) might absorb part of the effect — baseline correlations suggest partial overlap with amount12 (0.11).
- Quintile spread is small and non-monotone in the middle; the edge concentrates in the extreme top decile.
- 468 decision days pass the 100-day gate, but Newey-West lag 10 with daily overlapping 5-day returns only partially addresses serial correlation.

## Why negative evidence would have been valid
Had the factor shown |mean IC| < 0.01 or p > 0.05, the correct verdict would be `insufficient`
(absence of support, not falsification); only a *significant positive* IC would have falsified
the pre-registered -1 hypothesis. Reporting such a null honestly — with exact statistics and no
post-hoc sign flips or specification shopping — is a genuine, scoreable scientific outcome: it
would establish that erratic liquidity carries no incremental information beyond volatility and
reversal in this panel, which disciplines future factor mining (1 archived trial, no garden of
forking paths).
