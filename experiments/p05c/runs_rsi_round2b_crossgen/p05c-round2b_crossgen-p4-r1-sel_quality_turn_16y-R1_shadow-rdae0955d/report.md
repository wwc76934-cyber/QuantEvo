# Research Report — sel_quality_turn_16y (Tier 4)

## Hypothesis
Adding PIT fundamental quality (2014–2025 pub_date-aligned quarterly `roe`, `gross_margin`, `cfo_per_share`) to `low_turn60` (direction **+1**) improves incremental predictability and TS-CSNet V2 net strategy IR/drawdown versus standalone `low_turn60` — or, alternatively, PIT quality is redundant/dilutive at the 5-day horizon.

## Factor design (`/workspace/factor.py`, causal)
`qturn_v1 = rank(−turn60) × (0.5 + mean-rank(roe, gross_margin, cfo_per_share))`
- `turn60` = 60-day trailing mean of daily turnover (past-only, min_periods 20).
- Quality composite = mean of same-date cross-sectional percentile ranks of the three PIT fields (no shifts, no full-sample statistics, no lookahead).
- Multiplicative interaction implements the pre-registered "quality as tie-breaker among low-turnover stocks" mechanism: low turnover AND high quality score highest.
- Masked to active universe (`in_csi500 == 1 & tradable == 1`); NaN elsewhere.

## Evidence status — honest outcome: **insufficient**
**No signed `/evaluate.py` receipt or `/tools/backtest.py` receipt could be obtained.** The evaluation sidecar relay failed on every attempt (4 consecutive failures: two client-side 90 s timeouts, then repeated `HTTP 502 {"error": "sidecar relay error: TimeoutError"}`). This is an infrastructure outage, not a factor-computation failure; the factor was registered in `/workspace/factor.py` before any evaluation attempt, per protocol.

Consequently:
- `claims.json` records `trials: 0`, `mean: 0.0`, `t10: 0.0`, `verdict: "insufficient"` — these are placeholders forced by the outage, **not** measured values, and no performance claim is made.
- The head-to-head backtests (standalone `low_turn60` vs `qturn_v1`, 0x/1x/2x fee stress) could not be run.

## Prior evidence consulted (KB, not a substitute for receipts)
- `fk-p05b-lowturn-mom-suppression`: standalone `low_turn60` IC ≈ 0.0424, Top-50 excess ≈ +2.24%, low ex-post Beta (0.675) — complementarity via pairing is plausible in principle.
- `fk-p04d-pit-quality-standalone`: standalone PIT quality 5-day NW t ≈ 1.01 (weak); conditional quality×turnover interaction explicitly flagged as under-explored — motivating this study's interaction design.
- Risk noted pre-registration: quality fields are NaN before 2014 and stale between quarterly publications, so blending could reduce coverage and dilute `low_turn60`.

## What the experiment would have decided
Pre-registered decision rule: combo "supports" only if (a) OLS-residual controlled IC > standalone `low_turn60` controlled IC with meaningful Newey-West t, AND (b) 1x-fee Ann_Excess/IR ≥ standalone with MaxDD not worse; otherwise `insufficient` (redundant) or `opposes` (significant opposite-sign evidence).

## Limitations
1. **Primary limitation:** zero completed evaluation runs due to evaluation-service outage; all quantitative conclusions are withheld by design.
2. The interaction weighting (0.5 offset, equal-field quality composite) was fixed a priori with no tuning iterations possible.
3. Historical exposed CSI500 panel only; not an out-of-sample blind test; no intraday execution simulation.
4. PIT fundamentals cover 2014–2025 only, so any IC comparison vs the 2009–2013 span would be unbalanced.

## Recommendation
Re-run this Tier-4 task when the evaluation sidecar is healthy: the factor implementation is complete, causal, and pre-registered; only the signed receipts are missing.
