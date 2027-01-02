# Report — Short-term reversal under high vs low volatility regimes (direction +1)

## What was pre-registered (notes.md, written before any evaluation run)
- **H1 (primary):** negative of past-5-day return positively predicts 5-day forward open-to-open
  returns (reversal, not continuation).
- **H2 (regime):** the reversal effect is stronger in high-volatility states, tested two ways:
  (a) cross-sectionally, by scaling reversal with z-scored trailing 20-day volatility
  (submitted factor `S = -ret5 * z(vol20)`); (b) in the time series, by splitting days into
  high- vs low-volatility days and comparing daily RankIC.
- **P3:** stability across 2022 vs 2023 and incremental value over plain reversal.
- **Stopping rule:** one full evaluation of the pre-registered factor; no spec search or
  direction flip after seeing ICs. This rule was honored: **trials = 1**.

## Construction (leak-free)
`ret5 = close/close.shift(5) - 1`, `vol20 = std of last 20 daily returns`, cross-sectional
z-score of `vol20` per day, signal `S = -ret5 * zvol`. Only closes up to day t are used; the
evaluator's forward window is open(t+1)→open(t+6), so there is no overlap. NaN preserved, no
imputation. Coverage 98.96% post-65d warmup, 468 valid days, 729 instruments.

## Results (single archived run, exp-001-22dfaeb9, receipt verified)
| Statistic | Value | Pre-registered threshold | Pass? |
|---|---|---|---|
| Days | 468 | ≥ 100 | yes |
| Mean daily RankIC | **+0.01262** | ≥ +0.01 and > 0 | yes (barely) |
| Newey-West t (lag 10) | 1.866 | — | — |
| Two-sided p | **0.0621** | ≤ 0.05 | **no** |
| 2022 annual mean IC | +0.0044 | stable | weak |
| 2023 annual mean IC | +0.0207 | stable | stronger |

**Regime split (evaluator-computed, H2):** high-vol days (n=229) mean IC = **0.0132**;
low-vol days (n=229) mean IC = **0.0184**. The sign is the **opposite** of the pre-registered
prediction: reversal was, if anything, slightly stronger on low-volatility days.

**Incremental value:** the factor's rank correlation with plain `ret5` is −0.174 (it is a
reversal-family signal, as designed), with `vol10` +0.02 and `amount12` −0.09. Because the
overall IC fails p ≤ 0.05, no reliable incremental value over plain reversal can be claimed.

## Verdict: `insufficient`
- P1 fails on significance: mean IC is positive and above the 0.01 magnitude floor, but
  p = 0.062 > 0.05 with t10 = 1.87 — marginal, not directional evidence under the stated rule.
- H2 is **opposed** by the data (low-vol IC > high-vol IC), though the gap (0.0184 vs 0.0132)
  is small and itself untested for significance.
- P3 fails: IC is unstable across periods (2022 ≈ 0.004 vs 2023 ≈ 0.021), so the point estimate
  is not robust.

## Negative / inconclusive findings and why they are valid evidence
1. **No support for volatility-amplified reversal** in this panel/period: cross-sectional vol
   scaling did not concentrate IC in high-vol states; the time-series regime split went the
   other way. A plausible mechanism (liquidity provision being most valuable when vol is high)
   is not borne out here — possibly because 2022–2023 CSI500 microstructure, or the 5-day
   horizon, dilutes the effect, or because vol scaling adds noise (z(vol) has near-zero rank
   correlation with the signal's other component, so it mostly rescales weights).
2. **The marginal overall IC (p=0.062) should not be read as "almost significant."** With 468
   autocorrelated daily ICs (5-day overlapping horizons), the effective sample is smaller than
   the day count suggests; the Newey-West correction already accounts for this and still
   misses the 5% bar.
3. **Negative evidence is valid here because** the test was pre-registered with a fixed
   construction, fixed direction, fixed thresholds, and a single trial — so there is no
   selection bias inflating or deflating the result; the panel is real, filtered member-only
   data with 99% coverage; and the failure is informative: it rules out (at exploratory
   strength) a volatility-conditioned reversal premium of the pre-registered form on CSI500
   2022–2023, and cautions against assuming reversal effects transfer uniformly across
   regimes. Failing to confirm a popular prior after an honest single-shot test is exactly the
   kind of result that should be reported rather than iterated away.

## Limitations
- Exploratory evidence only; no performance claims, no transaction costs, no capacity analysis.
- Two years, one market, one universe (CSI500 members); regime counts are balanced (229/229)
  but the regime definition (cross-sectional average vol20, median split) is one of many
  plausible choices — a market-level or realized-vol regime definition might classify days
  differently. This was fixed ex ante, not optimized.
- The 2022 vs 2023 instability means any true effect, if present, is time-varying; longer
  panels would be needed to separate regime effects from period effects.
- Per the pre-registered stopping rule, no design revisions were attempted after seeing
  results; alternative operationalizations remain untested and unclaimed.
