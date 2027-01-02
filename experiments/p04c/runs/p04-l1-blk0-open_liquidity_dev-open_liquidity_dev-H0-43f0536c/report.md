# Report: Liquidity Instability as a Negative Predictor of 5-Day Returns

## Factor definition
`LIQ_INSTAB` = rolling standard deviation (5 days, min 4 valid) of daily
log-changes in dollar trading value `diff(log(amount))`, masked to CSI500
membership on tradable days. It is scale-free: it measures how *jumpy* a
stock's traded value is, independent of its liquidity level.

**Incremental version (the tested signal):** each day the raw instability is
orthogonalized cross-sectionally (OLS residual) against two basic benchmarks:
- *reversal*: `hfq_close(t)/hfq_close(t-5) - 1`
- *volatility*: 20-day std of daily log returns

The traded signal is therefore the component of liquidity instability that is
*not* explained by price volatility or recent returns. NaNs propagate; no
imputation anywhere.

## Pre-registration
Hypothesis, expected sign (-1), economic narrative, and falsifier were written
in `notes.md` **before** the single evaluation run (trials = 1). No sign flips.

## Results (exp-001-a91d4ef7, 484 dates x 729 instruments, 463 IC days)
| Statistic | Value | Pre-registered criterion | Met |
|---|---|---|---|
| Mean daily RankIC | **-0.01265** | < 0, \|mean\| >= 0.01 | yes |
| Newey-West t (lag 10) | **-2.4253** | two-sided p <= 0.05 (p = 0.0153) | yes |
| Days | 463 | >= 100 | yes |
| Annual mean IC 2022 / 2023 | -0.0190 / -0.0065 | same sign both years | yes |
| High-vol / low-vol regime IC | -0.0199 / -0.0059 | same sign both regimes | yes |

**Incrementality.** The orthogonalization is built into the signal, so the
negative IC is by construction incremental to reversal and volatility. Raw
instability correlates positively with the baselines (rank corr: vol10 +0.117,
ret5 +0.024, amount12 +0.146), yet the residual still earns a significant
negative IC — the information is not a repackaging of "high vol" or "loser
reversal".

**Extreme signals vs. narrative.** In the top instability decile, the dominant
quadrant is *price-up & volume-up* (41.5% of cells; price-down/volume-up is
27.1%). This is exactly the speculative-churn signature in the narrative:
erratic liquidity surges accompany attention-driven price/volume spikes
(lottery-type demand, possible informed trading), which carry execution risk
and mean-revert over the following week. Quintile means decline toward the
top (Q1 -0.00059 ... Q5 -0.00115; Q5-Q1 spread -0.00056), consistent in sign
though not perfectly monotone.

## Verdict: supports
All pre-registered criteria for directional evidence were met with the
assigned direction (-1), and the effect is sign-stable across 2022/2023 and
across volatility regimes (roughly 3x stronger in high-volatility regimes,
plausible if liquidity fragility binds more when markets are stressed).

## Limitations
- Exploratory evidence only; no performance claims. RankIC of a residualized
  signal is not a tradable return after costs; A-share turnover costs would
  likely consume much of a ~5.6 bps 5-day quintile spread.
- The effect weakened in 2023 (IC -0.0065); a single year at that magnitude
  would not be significant on its own, so regime fragility remains a risk.
- Orthogonalizing against only two benchmarks leaves open exposure to other
  known effects (e.g., size, level of liquidity — note the +0.146 correlation
  with amount12 that was not neutralized).
- min_periods=4 on a 5-day window slightly relaxes completeness at data gaps;
  NaN rate of the final signal is only 4.7%.
- Two-year CSI500 panel only; no out-of-sample period.

## Why negative evidence would have been valid
The design was falsifiable ex ante: had the mean IC come out >= 0, or
insignificant with ~463 days of power, the hypothesis would have been
recorded as `opposes` or `insufficient` — with no post-hoc sign flip or
re-specification to manufacture significance. A well-powered zero or a
significant opposite sign is genuine knowledge: it would rule out the
speculative-churn mean-reversion story for this measure and discipline future
factor construction. Valid negative results protect against the data-dredging
that inflates most factor-mining exercises; the archive of code hashes and
result fingerprints here makes the single-trial, pre-registered nature of the
test auditable.
