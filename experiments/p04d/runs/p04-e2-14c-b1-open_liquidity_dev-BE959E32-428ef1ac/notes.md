# Pre-registered hypothesis (written BEFORE any evaluation run)

## Factor: LIQ-STAB (liquidity-flow instability)
- Definition: for each stock-day, take d_t = log(amount_t) - log(amount_{t-1}) using only observed
  (non-NaN) amounts; factor = rolling std of d over the past 20 days (min 8 valid obs). No imputation.
- Economic narrative: erratic trading liquidity — sudden surges and dry-ups in dollars traded —
  marks speculative attention crowding (herding into/out of the name). Crowded, attention-driven
  names tend to mean-revert over the following week, and liquidity instability raises execution
  risk that is not compensated at short horizons. Hence higher instability -> LOWER 5-day returns.

## Expected sign
- Assigned direction: -1. Mean daily RankIC (factor vs fwd open(t+6)/open(t+1)-1) expected NEGATIVE.

## Falsifier (decided in advance, no post-hoc flips)
- Falsified if mean daily RankIC is positive and significant (p <= 0.05), i.e. instability predicts
  HIGHER returns.
- Narrative invalidated (even if raw IC < 0) if the signal does not survive orthogonalization
  against basic volatility (20d return std) and reversal (past 5d return) — i.e. it is just
  repackaged volatility/reversal.
- Insufficient evidence if < 100 usable days or |mean IC| < 0.01 or p > 0.05.

## Evaluation plan
1. Run /evaluate.py on raw LIQ-STAB.
2. Incremental test: daily rank-IC of LIQ-STAB orthogonalized (cross-sectional regression) to
   reversal + volatility; compare with baseline ICs. Also partial correlation.
3. Stability: mean IC by year (2022 vs 2023) and by simple volatility regime halves.
4. Extremes: top-decile vs bottom-decile average forward return; check top decile (most unstable)
   underperforms, consistent with the crowding story.
