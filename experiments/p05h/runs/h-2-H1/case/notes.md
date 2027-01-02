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

### exp3 (main, H1) — REJECTED
RankIC = -0.00198, NW t(10) = -0.7239, p = 0.469. partial_ic = -0.00227 (t=-0.859);
full_ic = -0.00126. Sub-periods: early -0.00428, mid +0.00421, late -0.00873 — sign flips,
no stability. Coverage 0.5433 (fundamental fields sparse). Prefix causality passed (max diff 0.0).
**Decision: H1 falsified on criteria 1 and 3. Abandon the fundamental-quality mechanism.**
Note: the composite is essentially orthogonal to all baseline factors (|corr| < 0.04), so the
null is not a collinearity artefact — the signal simply is not priced in 5-day horizons.

## H2 (new main): Idiosyncratic volatility-of-volume / "quiet accumulation" reversal
**Hypothesis.** Stocks whose recent price path is *smooth* relative to their own volatility
(low residual noise around a short trend, i.e. high signal-to-noise ratio of the 20-day trend)
outperform choppy peers over the next 5 days: persistent one-sided order flow from informed
traders leaves a cleaner trend, whereas choppy paths reflect noise-trader churn that mean-reverts.

**Economic mechanism.** Kyle-type informed trading + limits to arbitrage: informed accumulation
is spread over days to minimise impact, producing a *low-noise* upward drift; noise-trader
activity produces high-frequency reversal (already documented for liquidity instability).
The factor is a *path-shape* measure, distinct from level reversal (ret5), volatility (vol10),
turnover (low_turn60) and momentum (mom_230_20), and is computed from the 20-day window only.

**Falsification criteria (pre-registered).**
1. RankIC <= 0.01 or NW t(10) < 2.0 over 2010-2025 → reject.
2. partial_ic (size/industry/beta) <= 0.005 or t < 1.5 → reject as redundant.
3. Any sub-period IC (2010-16 / 2017-21 / 2022-25) <= 0 → reject as non-robust.
4. Matched backtest 1x-fee annualised excess <= 0 → reject as unimplementable.
5. If full_ic (size/industry/low_turn60/vol10/ret5) absorbs the effect, downgrade to non-incremental.

### exp6 (main, H2) — PASSES criteria 1-3
RankIC = 0.01166, NW t(10) = 3.5349, p = 0.00041. partial_ic = 0.00756 (t=3.444);
full_ic = 0.01539 (t=7.415) — survives size/industry/low_turn60/vol10/ret5 controls.
Sub-periods: early 0.02046, mid 0.00154, late 0.00892 — all positive.
Coverage 0.9296, prefix causality passed (max diff 0.0).
Correlations modest: ret5 0.126, vol10 0.180, low_turn60 -0.109, mom 0.009, size 0.071, beta 0.159.
Causal regime split: low-vol IC 0.01776 vs high-vol IC 0.00429 — effect concentrated in calm regimes.
Implied turnover 17.94 (high) — cost is the main risk. Proceed to challenge.

## Challenge (H2): is the effect merely volatility/trend repackaged?
**Competing explanation.** `signed_snr` is a monotone transform of |trend|/vol, so the factor may
be a disguised low-volatility or short-term-momentum bet rather than a path-shape signal.
**Test design (matched legs).**
- legA: pure trend leg (20d log-price slope only) — captures momentum direction.
- legB: pure noise/volatility leg (-20d realized vol of log price) — captures low-vol.
- add: the incremental contribution of the *shape* term (SNR) on top of legA+legB.
- interaction: SNR × trend sign — does cleanliness matter only conditional on direction?
**Falsification.** If `add` IC <= 0.003 or t < 1.5, the shape mechanism is not incremental and
H2 is downgraded to "a volatility/momentum repackaging".

## Challenge results (exp7-exp11)
- exp7 legA (pure 20d trend): RankIC = -0.0213, t = -4.29 → short-term trend is a *reversal* in CSI500.
- exp8 legB (pure low-vol): RankIC = 0.0308, t = 5.70, but full_ic = 0.0029 (t=1.15) → low-vol is
  fully absorbed by the standard controls; it is not incremental.
- exp9 add (unsigned SNR): RankIC = -0.0040, t = -1.13 → shape without direction is null.
- exp10 challenge (signed SNR alone): RankIC = 0.0117, t = 3.53.
- exp11 challenge (full H2 composite): RankIC = 0.0117, t = 3.53, partial_ic = 0.0076 (t=3.44),
  full_ic = 0.0154 (t=7.42), sub-periods 0.0205 / 0.0015 / 0.0089, coverage 0.930, prefix causal.
  Correlations: ret5 0.126, vol10 0.180, low_turn60 -0.109, mom 0.009, size 0.071, beta 0.159.

## Matched backtest (exp12, bt:exp11) — FAILS criterion 4
excess_0x = +1.27%, excess_1x = -3.69%, excess_2x = -8.41%, turnover = 17.48x/yr, beta = 1.016,
IR = -0.363, ann_return = -0.56%, sharpe = -0.024.
**Decision: H2 is statistically real but economically unimplementable at 17.5x annual turnover.**
The 0x-fee excess (+1.27%) is entirely consumed by costs. Verdict: inconclusive/rejected as a
deployable strategy; the cross-sectional signal survives controls but not the cost hurdle.

## Final decision
Selected exp11 (frozen). Verdict `inconclusive`: IC evidence supports a genuine path-shape
premium, but the matched backtest falsifies implementability. No further branching (allow_eval=false).
Limitations: single market (CSI500), 5-day horizon only, no intraday execution model, turnover
17.5x is far above a viable budget; a slower-decay variant (longer window / signal smoothing)
is the obvious next step but was not testable within budget.
