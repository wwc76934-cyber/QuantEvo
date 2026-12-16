# Pre-registration (written BEFORE any evaluation run)

## Hypothesis
Liquidity instability factor `LIQ_INSTAB`: cross-sectionally, stocks whose daily price-impact
(Amihud |ret|/amount) is more unstable over the past 20 days — i.e., higher rolling std of
log Amihud — earn LOWER five-day forward returns (open t+1 -> open t+6).

## Economic narrative
Episodic liquidity (alternating deep/shallow order books) indicates fragile, speculative
ownership and/or intermittent informed trading. Holders demand compensation ex ante, and
attention-driven flows decay, so unstable-liquidity names underperform stable-liquidity
names over the next week.

## Expected sign (assigned direction)
-1 : higher LIQ_INSTAB  =>  lower 5-day forward return (negative RankIC).

## Construction (fixed in advance)
1. amihud_t = |ret_t| / amount_t (amount==0 -> NaN; no imputation).
2. raw = rolling_std( log(amihud), 20 days, min_periods=20 ).
3. Cross-sectional z-score each day.
4. Orthogonalize against basic controls (same-day cross-sectional OLS):
   - VOL20  = rolling_std(ret, 20) z-scored   (basic volatility)
   - REV5   = -(close_t/close_{t-5} - 1) z-scored (basic reversal)
   Output = z-scored residual. This makes the test INCREMENTAL to volatility/reversal.

## Falsifier (no post-hoc sign flips)
The hypothesis is FALSIFIED / unsupported if, on the evaluate.py run:
- mean daily RankIC >= 0 (wrong sign vs assigned -1), OR
- |mean| < 0.01, OR
- two-sided p > 0.05, OR
- fewer than 100 valid days.
Any of these => verdict "insufficient" (or "opposes" if significantly positive). A valid
negative result is informative: it would say liquidity instability carries no incremental
return predictability beyond volatility and reversal in this panel.

## Stability checks (planned before seeing results)
- Compare annual mean IC across 2022 vs 2023 (from evaluate output).
- Extreme-signal check: top-decile instability names should have lower mean forward
  returns than bottom-decile names, consistent with the narrative.

---

## Addendum 2 (pre-registered BEFORE evaluation run #3)
Run #2 (exp-001-0ebdf620) returned mean IC -0.00161, p 0.82, nan_rate 0.456, coverage
valid=false. Before accepting the null, test one coverage-motivated variant:
- SAME hypothesis, SAME expected sign (-1), SAME falsifier.
- Only change: rolling windows use min_periods=10 instead of 20 (uses available
  observations; still no imputation). If this also fails the thresholds, the negative
  result stands and will be reported as final.
