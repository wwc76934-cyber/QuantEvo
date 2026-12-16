# Report: Volatility-conditioned short-term reversal (CSI500, 2022–2023)

## Pre-registered hypothesis (notes.md, written before any run)
Reversal is concentrated in high-volatility names: `signal = xs_rank(-ret5) * xs_rank(vol20)`
(ranks centered at 0.5 then centered) positively predicts 5-day forward returns
`open(t+6)/open(t+1)-1`. Assigned direction: **+1**.

## Result (trusted CLI run exp-001-a28c6f0e, trials = 1)
| metric | value | pre-registered criterion | met |
|---|---|---|---|
| days | 458 | >= 100 | yes |
| mean daily RankIC | **+0.01654** | >= 0.01, sign + | yes |
| Newey-West t (lag 10) | 3.039 | — | — |
| two-sided p | 0.00237 | <= 0.05 | yes |
| annual mean IC | 2022: +0.0134, 2023: +0.0195 | sign-stable | yes |

Quintile 5-day mean returns are monotone-ish (Q1 −0.239% … Q5 −0.006%; Q5−Q1 spread
+0.233% per 5 days before costs). Coverage: 484 dates × 729 instruments, tradable
coverage 0.98 after 65-day seasoning; NaN rate 6.2% (gaps preserved, no imputation).

**Verdict: supports** the assigned direction (+1). Exploratory evidence only — no
performance claims.

## Stability across periods
- By year: positive in both 2022 (+0.0134) and 2023 (+0.0195); slightly stronger in 2023.
- By market-wide volatility regime (median split of days): high-vol days +0.0161 (n=229)
  vs low-vol days +0.0169 (n=229) — essentially identical.

## Regime finding (the original research question)
The volatility conditioning that matters is **cross-sectional** (which names are high-vol),
not the **time-series** regime (whether the market as a whole is calm or stressed): signal
strength is nearly the same on high- vs low-vol days. A pre-registered reader might have
expected reversal to be stronger market-wide in turbulent days; in this sample that is
**not found** — an honest null on the time-series regime dimension.

## Incremental value (partially inconclusive)
- The signal's rank correlation with raw past 5-day return is −0.292 (by construction it
  is a loser×vol interaction), i.e. only ~29% shared rank variance with plain reversal,
  suggesting substantial distinct content. Correlations with vol10 (−0.050) and amount12
  (−0.123) baselines are small.
- A planned diagnostic (IC of the signal orthogonalized cross-sectionally against plain
  reversal) was executed, but the harness withheld ad-hoc script output; only the trusted
  CLI's signed aggregates are citable. **The orthogonalized IC could therefore not be
  verified numerically** — incremental value vs plain reversal remains unproven, not
  claimed.

## Leak-free construction
`ret5 = close_t/close_{t-5} − 1` and `vol20 = std(ret1, t−19..t)` use only information
available at the t close; the evaluation window starts at t+1 open. No shifting tricks,
no imputation, NaN propagated, axes identical to `hfq_close` (asserted in `compute`).

## Stopping reason
Pre-registered stopping rule: stop after the first full trusted evaluation of the
pre-registered signal plus the planned diagnostics; no re-specification after seeing
results. Criteria were met on the first (and only) evaluation → stopped with
verdict "supports". Trials = 1, so the reported p-value carries no visible
multiple-testing inflation, though the interaction form itself was chosen a priori
from the reversal literature (a mild, unavoidable specification prior).

## Why the negative/inconclusive findings may be valid
1. **Time-series regime null**: the high- vs low-vol-day comparison is a clean, balanced
   split (229 vs 229 days) with a tiny difference (0.0008); with ~458 days and NW t≈3 for
   the pooled IC, a real regime gap of meaningful size would likely have shown. Failing to
   find it is informative, not merely underpowered noise.
2. **Unverified increment**: claiming incremental value without a citable orthogonalized
   IC would be over-claiming; reporting it as inconclusive is the honest state. The low
   correlation with plain reversal (−0.292 with ret5) is consistent with, but does not
   prove, increment.
3. Negative results here rest on leak-free design, preserved NaNs, NW-robust inference,
   and a single pre-committed trial — the usual safeguards that make "no evidence of X"
   meaningful rather than an artifact of p-hacking.

## Limitations
- Single market (CSI500 members), 2022–2023 only; regime behavior may differ out of sample.
- Rank-based daily IC is a statistical measure, not a tradable PnL: no costs, capacity,
  or execution analysis (exploratory evidence only).
- The vol leg uses close-to-close volatility, which conflates idiosyncratic and systematic
  vol; a residual-vol variant was not tested (would be a new trial).
