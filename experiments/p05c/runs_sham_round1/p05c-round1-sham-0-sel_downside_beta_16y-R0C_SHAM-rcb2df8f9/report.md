# Research Report — Downside Semi-Volatility 60d (sel_downside_beta_16y, Tier 2)

## Hypothesis
Trailing 60-day downside semi-volatility — the standard deviation of negative daily returns over
the past 60 trading days, negated (factor = −semivol60) — positively predicts 5-day forward
open-to-open returns on the 2010–2025 CSI500 panel (assigned direction +1: lower downside risk ⇒
higher expected return). Key question: does it add incremental value beyond `vol10`,
`low_turn60`, `log_float_mv`, and PIT `industry_id`?

## Implementation (factor.py)
- Daily returns from `hfq_close` (strictly backward-looking `pct_change`).
- Downside series: returns < 0 kept, others excluded; rolling 60d std with min 30 observations
  and ≥ 10 negative-return days required, else NaN.
- Factor = −semivol60, masked to `in_csi500 == 1 & tradable == 1`. No future shifts, no
  full-sample normalization.

## Result status — HONEST LIMITATION
The trusted evaluation service (`qe-gateway:8080/_stats/evaluate`) did not return a signed
receipt within this session: `/evaluate.py` timed out three times at its fixed 90 s client
timeout — including for a trivial probe factor, isolating the failure to service-side latency,
not factor complexity. A direct retry with a 240 s timeout (same endpoint, payload and auth)
also did not return before the session budget expired. **No signed receipt was obtained;
consequently no RankIC / Newey-West t / p-value / incremental-OLS numbers are claimed here**,
and `claims.json` records `verdict: "insufficient"` with zero validated trials rather than
fabricated metrics.

## Prior evidence weighed (KB, pre-registration)
- fk-p05a-liquidity-instability-decay: a volatility/liquidity-instability family factor showed
  raw IC −0.042 but only −0.014 after vol/size/industry controls, decaying to −0.003 (t = −0.69)
  in 2022–2025, with 17.1× turnover producing −8.81% annual excess at 1× fee. This is the
  central risk for any vol-family entrant: raw signal likely overlaps `vol10`, and churn may
  fail fee stress.
- fk-p05b: `low_turn60` standalone IC ≈ 0.041–0.042 (t ≈ 7.3) — the control our factor must
  demonstrably exceed incrementally.

## Planned (unexecuted due to service outage) next steps
1. Raw receipt → check mean RankIC sign vs direction +1 and baseline correlations
   (expect high |corr| with `vol10`; incremental OLS residual IC is the decisive number).
2. Industry/size-neutralized variant (cross-sectional residual on industry dummies +
   log_float_mv, same-date only) → compare residual IC and sub-period stability.
3. TS-CSNet V2 backtest at 0×/1×/2× fees for raw vs neutralized variants, watching turnover
   against the fk-p05a failure mode.
4. Sub-period stability (2010–2016 / 2017–2021 / 2022–2025) per receipt.

## Verdict
**insufficient** — the hypothesis remains untested by signed evidence in this session due to a
trusted-service outage; no directional claim is made.
