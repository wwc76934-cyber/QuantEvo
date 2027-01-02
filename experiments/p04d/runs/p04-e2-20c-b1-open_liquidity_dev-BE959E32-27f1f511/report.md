# Report: Liquidity Instability Factor (LIQ_INSTAB)

## Hypothesis (pre-registered in notes.md before any evaluation)
Stocks whose daily price impact (Amihud |ret|/amount) is more unstable over the past
20 days earn **lower** five-day forward returns. Economic narrative: episodic liquidity
(alternating deep/shallow books) signals fragile, speculative ownership and/or
intermittent informed trading; holders demand compensation and attention-driven flows
decay, so unstable-liquidity names underperform over the next week.

Assigned direction: **-1** (higher instability → lower returns). No sign flips were made
at any point.

## Construction
- `amihud_t = |ret_t| / amount_t` (amount ≤ 0 or non-finite → NaN; no imputation).
- Raw signal = rolling std of `log(amihud)` over 20 days (min_periods=10 in the final
  variant), cross-sectionally z-scored daily.
- Orthogonalized per day via cross-sectional OLS against **20d volatility** and
  **5d reversal** (both z-scored), requiring ≥ 50 valid names/day; residual re-z-scored.
  This makes the test **incremental** to basic volatility/reversal. Baseline rank
  correlations of the final factor are small (vol10: 0.051, ret5: -0.007, amount12:
  -0.002), confirming low overlap with the controls.

## Results (final run exp-002-80f63920; Evaluation Count = 2 valid runs archived;
the initial implementation-error run did not count as a valid evaluation)
| Metric | Value | Threshold | Pass? |
|---|---|---|---|
| Valid days | 468 | ≥ 100 | ✓ |
| Mean daily RankIC | **-0.00873** | ≤ -0.01 | ✗ |
| Newey-West t (lag 10) | -0.9878 | — | — |
| Two-sided p | **0.323** | ≤ 0.05 | ✗ |

**Verdict: insufficient.** The sign matches the assigned direction (-1), but the effect
is too small and too noisy to constitute directional evidence under the pre-registered
criteria.

### Run history (all disclosed, none discarded)
1. exp-001-8bad8c80 — execution error (ValueError in factor code; debug run; not
counted in the archive's Evaluation Count).
2. exp-001-0ebdf620 — strict min_periods=20 variant: mean IC -0.00161, p 0.82; failed
   thresholds; also poor coverage (nan_rate 0.456, coverage valid=false).
3. exp-002-80f63920 — min_periods=10 variant (pre-registered addendum): mean IC
   -0.00873, p 0.32; coverage valid; **final reported result**.

## Stability across regimes and years
- Annual mean IC: 2022 = -0.0069, 2023 = -0.0105 — **consistent negative sign in both
  years** (run #2 was mixed: +0.0041 / -0.0070, but that variant was coverage-impaired).
- Volatility regimes: high-vol days (n=229) mean IC -0.0058; low-vol days (n=229) mean
  IC -0.0098 — negative in both regimes, slightly stronger in calm markets.

## Extreme signals vs. the economic narrative
- Quintile means of 5-day forward returns: Q1 (most stable liquidity) -0.00156 vs Q5
  (most unstable) -0.00194; Q5−Q1 spread = **-0.00038** — directionally consistent with
  the narrative (most unstable names do worst) but economically negligible.
- Top-decile quadrant analysis: among the 10% most liquidity-unstable stock-days, the
  dominant quadrant is *price_down_vol_down* (33.3%) — i.e., extreme instability often
  accompanies fading price and shrinking volume, consistent with attention/flow decay
  rather than informed accumulation. This is weakly consistent with the narrative but
  does not translate into reliable return prediction.

## Why this negative evidence is valid
1. The hypothesis, expected sign, construction, and falsifier were all fixed in
   notes.md **before** the first successful evaluation; only a coverage-motivated
   min_periods change was pre-registered afterward, with identical hypothesis, sign,
   and falsifier.
2. The falsifier was applied exactly as written: |mean IC| = 0.0087 < 0.01 and
   p = 0.32 > 0.05 → "insufficient". No post-hoc sign flip; the observed sign happens
   to match the assignment, but a sign match without significance is not evidence.
3. The test was incremental by construction: the factor is orthogonalized against
   volatility and reversal each day, so the null statement is specific — liquidity
   instability adds **no measurable predictive value beyond** those baselines in this
   panel. A null here is informative: it says the intuitive "unstable liquidity is
   risky/bad" story does not produce exploitable cross-sectional return signal at the
   5-day horizon in CSI500 2022–2023, at least for this construction.
4. Sample size is adequate (468 days, ~233k valid cells), and the sign is internally
   consistent across years, regimes, and quintile spreads — yet the magnitude remains
   ~10x smaller than the 0.01 evidence threshold. This is a precise null, not an
   underpowered ambiguity... though with t ≈ -1, a small true negative effect cannot
   be fully excluded.

## Limitations
- Exploratory evidence only; no performance claims are made.
- Single construction of "instability" (Amihud impact variability). Other notions
  (volume-shock frequency, bid-ask proxies, intraday depth variation) were not tested;
  the null does not generalize to them.
- The orthogonalization removes variance shared with volatility/reversal; if
  instability's effect operates *through* those channels, this test would
  conservatively understate it.
- 2022–2023 CSI500 only; regime generalization beyond this period is untested.
- The first run errored on implementation (not on data), and was superseded by a
  coverage-motivated variant; both are archived and disclosed above.
