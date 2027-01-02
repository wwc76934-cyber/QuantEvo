# Pre-registration (written before any evaluation run)

## Research question
Does short-term price reversal (past losers outperforming past winners over the next 5 days)
behave differently under high vs low volatility regimes in the CSI500 panel (2022-2023)?

## Hypothesis (H1)
Short-term reversal is STRONGER in high-volatility regimes. Operationalization: weight the
past-5-day reversal signal by the stock's recent-volatility percentile within the cross-section.
- signal(t) = -ret5(t) * pct_rank(vol20(t))
- ret5(t) = close(t)/close(t-5) - 1 (hfq_close, info up to t only)
- vol20(t) = std of daily close-to-close returns over the last 20 days ending at t
- pct_rank: cross-sectional percentile rank of vol20 among stocks with valid ret5 that day

Direction assigned: +1 (higher signal predicts HIGHER 5-day forward returns).
Prediction: mean daily RankIC > 0 with |mean| >= 0.01, days >= 100, p <= 0.05.

## Leak-free design
- Only close prices up to and including day t enter the signal; evaluation uses open(t+6)/open(t+1)-1.
- No imputation: NaN where close history insufficient (first 20+ days per name) or observation inactive.
- No future data, no cross-day centering that leaks (percentile rank is within-day cross-section only).

## Stability / incremental checks (planned)
- Split sample into first vs second half of dates; compare mean IC per half.
- Baseline comparison: plain reversal -ret5 (no vol weighting) vs vol-weighted version;
  incremental value = improvement in mean IC / t.

## Stopping rules (pre-registered)
- Stop after the first valid archived evaluation of the pre-registered signal, plus at most one
  baseline run for the incremental check. No re-specification after seeing results; no direction flip.
- If days < 100, |mean| < 0.01, or p > 0.05 -> verdict `insufficient` (negative/inconclusive evidence
  is reported honestly and is a valid outcome). Falsification of H1 requires significant opposite-sign IC.

## Negative-evidence validity
A precise null (tiny |mean|, large p) is valid evidence AGAINST H1's practical usefulness under this
design: with ~450+ stocks/day and ~480 days, power is adequate to detect |IC| ~ 0.01, so failure to
reach it suggests the vol-regime amplification of reversal is absent or too weak to exploit. It is
still exploratory (one market, two years, one operationalization), so `insufficient` ≠ proof of absence.
