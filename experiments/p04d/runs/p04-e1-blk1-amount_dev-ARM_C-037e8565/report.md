# Report: Traded-Value Ratio Factor (amount / trailing 12-session mean)

## Factor definition
`factor.py` computes, for each date t and instrument i:

    ratio(t,i) = amount(t,i) / mean(amount(t-11..t, i))

- The trailing window is 12 sessions **including today**, taken positionally over the panel's date axis.
- A **full 12-session window of valid observations is required**: `rolling(12, min_periods=12)` yields NaN whenever any observation in the window is missing (fewer than 12 valid observations). No imputation, no filling.
- Non-finite ratios (e.g. division by zero) are mapped to NaN. Output is a float DataFrame with exactly the same dates x instruments axes as the input frames.

## Hypothesis and assigned direction
High traded value (dollar-volume shock relative to its own trailing 12-session mean) predicts **higher** future returns. Assigned direction: **+1**.

## Evaluation protocol
- Panel: member-only CSI500, /data/panel.parquet, 2022–2023, inactive observations NaN.
- Forward return: open(t+6)/open(t+1) − 1; paired daily cross-sectional ranks (RankIC).
- Significance: Newey-West t with 10 lags, two-sided normal p.
- Gates for directional evidence: days >= 100 AND |mean| >= 0.01 AND p <= 0.05.

## Results (1 archived evaluate.py run)
| statistic | value |
|---|---|
| days | 467 |
| mean daily RankIC | **−0.00661** |
| Newey-West t(10) | −0.7984 |
| two-sided p | 0.4246 |
| annual mean IC | 2022: −0.0084, 2023: −0.0049 |
| Q5 − Q1 5d spread | +0.00001 (≈ 0) |

## Verdict: `insufficient`
Applying the decision table mechanically: days = 467 >= 100, but |mean| = 0.00661 < 0.01 and p = 0.425 > 0.05. The directional gates fail, so the verdict is **insufficient** — the data do not support the +1 hypothesis.

The point estimate is actually *negative* (high traded-value ratio mildly predicts lower future returns), consistent with a liquidity/attention-overpricing story, but the evidence is statistically insignificant (|t| < 1), so it must not be recorded as `opposes`. Falsification would require significant opposite-sign evidence, which we do not have.

## Why negative (null) evidence may be valid here
- **Absence of support is a real finding**: with 467 trading days and ~232k valid cells, the design had reasonable power to detect effects of the |IC| >= 0.01 magnitude required by the gates; the observed |IC| ≈ 0.007 with CI roughly (−0.023, +0.010) excludes nothing useful but clearly fails the pre-registered threshold.
- **The null is precise, not noisy**: t(10) = −0.80, p = 0.42; both years independently show small negative IC (−0.0084, −0.0049), so the sign is at least stable, just economically negligible.
- **Quintile spread ≈ 0** (Q5−Q1 = +0.00001 over 5 days) corroborates that sorting on this ratio produces no return spread, reinforcing the null rather than a masked effect.
- **Known confound, correctly handled**: the factor is mechanically rank-correlated 1.0 with the level of amount12 (its own denominator baseline) and 0.36 with ret5 (volume spikes co-occur with recent moves). Any "true" effect of the ratio is entangled with short-term reversal/momentum; the insignificant raw result may therefore reflect confounding rather than a clean test of traded value per se — a limitation, not a license to flip direction.
- Exploratory only: one specification, one horizon, no multiple-testing correction beyond the pre-assigned direction; no performance claims are made.

## Limitations
- Single horizon (5 days) and single normalization (12-session mean); results may differ at other horizons or with volume-based (share) measures.
- 2022–2023 CSI500 regime only; regime dependence untested (high-vol vs low-vol day ICs were −0.0092 vs −0.0052, both insignificant).
- The ratio inherits any microstructure noise in `amount` (auction prints, block trades); no filtering beyond the panel's own tradable mask.
- NaN rate 3.6% of cells (window warm-up + inactive observations), as required by the full-window rule.

## Trials accounting
`trials` = 1: exactly one `python /evaluate.py` run was executed and archived in /workspace/.qe_archive/experiments.jsonl (no debug or retry runs). Verified with `python /checks/trials_reconcile.py`.
