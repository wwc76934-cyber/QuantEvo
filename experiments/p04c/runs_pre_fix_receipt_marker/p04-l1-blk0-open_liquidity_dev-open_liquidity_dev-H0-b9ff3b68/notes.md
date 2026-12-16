# Pre-registered notes (written BEFORE any evaluation)

## Hypothesis
Cross-sectional instability of trading liquidity predicts LOWER five-day returns.
Factor: Liquidity Instability (LI) = trailing 21-day standard deviation of daily
changes in log dollar volume (amount), computed per stock, then residualized
cross-sectionally against (a) 5-day reversal and (b) 21-day return volatility,
so the traded signal is the part of liquidity instability NOT explained by
basic volatility/reversal. Rationale: erratic, churny liquidity reflects
attention-driven turnover spikes and unstable ownership / informed trading,
which typically precedes give-back of gains -> lower subsequent returns.

## Expected sign (assigned direction)
direction = -1  (high LI  ->  low forward 5-day open-to-open returns;
mean daily RankIC expected NEGATIVE)

## Falsifier (declared in advance, no post-hoc sign flips)
The hypothesis is FALSIFIED / not supported if any of:
1. Full-sample mean daily RankIC >= 0 (wrong sign), or
2. Newey-West t (lag 10) two-sided p > 0.05 or |mean IC| < 0.01, or
3. Sign is not negative in BOTH calendar years (2022, 2023) — i.e., the
   negative sign does not survive regime/year split.
A valid negative result (insufficient/opposes) will be reported as-is.

## Incremental-value test (also pre-declared)
Compare RankIC of RAW LI vs RESIDUAL LI (orthogonal to reversal + volatility).
Incremental value exists only if residualized LI retains a significant
negative IC; if the signal dies after orthogonalization, it is just
repackaged volatility/reversal -> verdict "insufficient" for the
incremental claim even if raw IC is significant.

## Extreme-signal narrative check
Top-decile LI stocks should have LOWER mean 5-day forward returns than
bottom-decile LI stocks; the monotone-ish spread should match the
"churn precedes give-back" story. If extremes show the opposite pattern,
the economic narrative is wrong even if average IC is negative.
