# Report: Liquidity-Flow Instability (LFI) as a daily measure of trading-liquidity instability

## Factor definition
LFI_t = std over the last 5 trading days of Δlog(amount) (day-over-day change in log dollar
volume), requiring ≥ 3 valid daily changes and a current observation of `amount`.
Scale-free and level-free: it measures the erraticness of the liquidity *flow*, not its level
and not price dispersion. No imputation; inactive observations stay NaN.

## Pre-registered hypothesis (notes.md, written before any evaluation)
Higher liquidity-flow instability → LOWER 5-day forward returns (assigned direction −1).
Narrative: erratic liquidity reflects flighty, attention-driven order flow — bursts of
transient one-sided demand and liquidity-provider withdrawal rather than a stable buyer base.
Prices carried by unstable flow are more likely to have been temporarily pushed up and to
drift back down over the following week.

## Results (trusted CLI, exploratory only)

### Evaluation #1 — raw LFI (exp-001)
| metric | value |
|---|---|
| days | 475 (484 dates × 729 instruments, 99.7% tradable coverage) |
| mean daily RankIC | **−0.01915** |
| Newey-West t (10 lags) | **−3.377** |
| two-sided p | **0.00073** |
| 2022 / 2023 mean IC | −0.0275 / −0.0107 (both negative) |
| high-vol / low-vol regime IC | −0.0248 / −0.0140 (both negative) |
| Q5−Q1 5-day return spread | −0.00062 (negative, as predicted) |

Meets the evidence bar (≥100 days, |mean| ≥ 0.01, p ≤ 0.05) and matches direction −1.
→ **Verdict: supports** (for the primary hypothesis).

### Evaluation #2 — incrementality (exp-002): LFI residualized vs reversal + volatility
Cross-sectional rank-regression residual of LFI against 5-day reversal (ret5) and 20-day
volatility (vol20), same evaluation protocol:
mean RankIC **−0.00917**, NW t **−1.616**, p **0.106**; 2022 −0.0159 / 2023 −0.0024;
high-vol −0.0155 / low-vol −0.0037; Q5−Q1 spread −0.00062.
Residual correlations drop to 0.07 (vol10) and 0.05 (ret5), confirming the controls absorbed
the shared component (raw LFI correlated ~0.22–0.23 with all three baselines).

**Interpretation.** The residual keeps the predicted negative sign in every cut (both years,
both regimes, quintile spread), and t = −1.62 sits exactly at the pre-committed |t| ≥ 1.6
threshold — but it fails the task's directional evidence bar (|mean| 0.0092 < 0.01,
p 0.106 > 0.05). Honest conclusion: roughly half of raw LFI's predictive content overlaps
with basic volatility/reversal; the remaining incremental component is directionally
consistent but **not established** at the required bar. The primary hypothesis (raw LFI
predicts lower returns) is supported; the *incremental* claim is suggestive only.

### Extreme signals vs the economic narrative
- Raw LFI top decile (n≈23,800 stock-days): dominant quadrant is **price-up-on-volume-up
  (52%)** — the most liquidity-unstable stocks typically move *up* on volume bursts, exactly
  the "transient one-sided demand pushes price up" mechanism the narrative requires, followed
  by underperformance over the next 5 days (negative Q5−Q1 spread).
- Residual-LFI top decile: dominant quadrant flips to price-down-on-volume-up (33%) — once
  volatility/reversal are removed, the remaining instability signal aligns with
  distribution-day (down on heavy volume) behavior, also consistent with liquidity-provider
  withdrawal.

## Limitations
1. **Two correlated years only (2022–2023).** Year stability is checked, but no bear/bull
   cycle diversity; 2023 IC is roughly half of 2022's, so decay cannot be ruled out.
2. **Incrementality is marginal.** p = 0.106 for the residual; with 475 days a t of −1.62 is
   fragile. More data or a sharper definition (e.g., Amihud-impact instability) is needed
   before claiming value beyond volatility/reversal.
3. **Amount is a proxy for liquidity**, not true turnover (no free-float shares available);
   Δlog(amount) also embeds price movement through the dollar-value channel.
4. **Quintile pattern is not monotonic** in the raw factor (Q1 has the highest mean return,
   Q3 the lowest); the signal lives mainly in the unstable tail, not across all quintiles.
5. **Multiple trials:** 2 evaluations; the first was the pre-registered primary, the second a
   pre-registered incrementality check — no post-hoc specifications were tried, but any
   repeated testing inflates false-positive risk.
6. **Exploratory evidence only.** RankIC of −0.019 is small in economic terms; nothing here
   is a performance claim, and transaction costs are not modeled.

## Why negative evidence may be valid here
The protocol is symmetric and pre-committed: the falsifier in notes.md specified *before*
evaluation that a persistent zero-or-positive IC, or a residual collapsing to noise, would
falsify the hypothesis — and that an opposite-sign significant IC would be reported as
"opposes", not discarded. A negative result is informative because (a) the measure was
constructed from an explicit economic mechanism, so failure localizes the problem to the
mechanism rather than to data mining; (b) the evidence bar (|mean| ≥ 0.01, p ≤ 0.05, ≥100
days) is fixed in advance, so "insufficient" cannot be quietly upgraded by re-running with
tweaked windows; and (c) sign flips after seeing results are prohibited, which makes a
reported null a real constraint on future specifications. Had the residual test come out
null, the valid conclusion would have been "liquidity-flow instability is repackaged
volatility/reversal" — itself a useful, publishable finding.
