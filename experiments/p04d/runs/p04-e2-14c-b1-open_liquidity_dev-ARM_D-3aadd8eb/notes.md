# Pre-registered research notes

## Hypothesis H1 (pre-registered before any evaluation)
**Measure**: Liquidity churn instability (LCI). For each stock-day, turnover = volume/tradable.
Daily log liquidity change: d_t = log(turnover_t) - log(turnover_{t-1}).
LCI_t = rolling std of d_t over trailing 20 days (min_periods=10), winsorized cross-sectionally at 1%/99%.

**Economic narrative**: Stocks whose trading activity churns erratically (spikes/collapses of
participation) signal disagreement, fragile ownership, or informed/episodic trading. Market makers
and liquidity demanders withdraw when liquidity supply is unstable, so the stock should carry a
liquidity-risk premium discount near-term: high LCI -> LOWER 5-day returns.

**Expected sign**: -1 (assigned direction -1). RankIC(mean) expected negative.

**Falsifier**: If mean daily RankIC over >=100 days is >= 0 (or |mean| < 0.01 with p > 0.05),
H1 fails as stated. No sign flips permitted after seeing results.

**Incrementality plan**: LCI must add value beyond (a) basic return volatility (20d std of log
returns) and (b) 5-day reversal (past 5-day return). Test via cross-sectional orthogonalization:
residualize LCI on {past5ret, vol20} each day; the residual's IC is the incremental test.

**Regime stability**: compare mean IC by calendar year (2022 vs 2023) and by high/low
cross-sectional volatility regimes.

**Extreme signals**: top-decile LCI names should be recent liquidity-spike names (turnover
burst then decay), not simply illiquid small names; check narrative coherence qualitatively.

## Result of H1-incremental run (exp-001)
Residualized LCI: mean RankIC -0.00012 (t10 -0.015, p 0.988), 468 days -> no incremental value.
Annual IC flips sign (2022 -0.0118, 2023 +0.0113); high-vol days -0.0145 vs low-vol +0.0138.
Baseline rank correlations of the factor are near zero by construction (vol10 0.068, ret5 0.016).

## Hypothesis H2 (pre-registered before evaluation)
**Measure**: raw LCI (same 20d std of daily log turnover changes, winsorized 1/99), NOT
residualized. This is the primary H1 measure; the exp-001 run tested only its incremental
component.
**Expected sign**: -1 (assigned). **Falsifier**: mean RankIC >= 0, or |mean| < 0.01 with
p > 0.05 over >= 100 days. No sign flips after seeing results.
**Interpretation rule set in advance**: if raw LCI is significantly negative but the exp-001
residual is not, the honest conclusion is that LCI's apparent signal is fully explained by
basic volatility/reversal (no incremental value), and the submitted factor's verdict follows
the submitted definition.
