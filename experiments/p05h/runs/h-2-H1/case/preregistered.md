# Research Notes — CSI500 Cross-Sectional Hypothesis (Pre-registered)

## H1 (main): Earnings-quality drift under investor underreaction
**Hypothesis.** Within the dynamic CSI500 universe, stocks whose accruals are low relative to
cash generation (high CFO-to-net-income backing, i.e. high `cfo_per_share` scaled by earnings
and assets) and whose profitability is improving (`roe`, `gross_margin`, `np_yoy`) earn higher
5-day forward returns than low-quality peers, after controlling for size, industry, beta,
short-term reversal, volatility and turnover.

**Economic mechanism.** Sloan (1996) accrual anomaly + PEAD: cash-backed earnings are more
persistent than accrual-heavy earnings; the market under-reacts to the persistence difference,
so a long-horizon drift accrues to high-quality names. In the CSI500 (mid-cap, retail-heavy,
high analyst coverage gap) mispricing is plausibly larger and slower to correct. The signal is
fundamental, not price-based, so it is orthogonal to the liquidity/reversal family already
falsified in the KB (`fk-p05a-liquidity-instability-decay`).

**Falsification criteria (pre-registered).**
1. Rank IC (5-day forward) <= 0.01 or Newey-West t(10) < 2.0 over 2010-2025 → reject.
2. Incremental IC after controlling size/industry/beta (partial_ic) <= 0.005 or t < 1.5 → reject as redundant.
3. Sign instability: IC in any of 2010-16 / 2017-21 / 2022-25 sub-periods <= 0 → reject as non-robust.
4. Matched backtest: 1x-fee annualized excess <= 0 → reject as unimplementable.
5. If the effect is fully absorbed by `full_ic` controls (size/industry/low_turn60/vol10/ret5),
   the claim is downgraded to "not incremental".

**Decision rule.** Proceed to a substantive challenge (matched control legs + interaction) only if
criteria 1-3 pass. Otherwise stop and report the negative result.

## Experimental log
- (pending) exp main: quality composite (cash-backed earnings + profitability improvement).
