# 16-Year Long-Horizon Re-Verification: Residualized Liquidity-Instability Factor (CSI500, direction -1)

## Design (strictly causal)

Factor pipeline implemented in `factor.py` (per-date cross-sections only; no full-sample medians, no future lookahead):

1. **Raw instability measures** (trailing windows on `amount`):
   - `vol_amt10` = std of daily log(amount) over trailing 10 days (min 6 obs).
   - `cv20` = std/mean of daily amount over trailing 20 days (min 10 obs).
2. **Combination** = per-date cross-sectional rank average of the two (each rank pct 0-1).
3. **Controls** (all trailing/point-in-time): `vol10` = 10d std of daily hfq-close returns; `ret5` = 5d close return; `lmv` = log(float_mv); each cross-sectionally z-scored per date.
4. **Residualization**: per date, OLS of the combined instability rank on [1, z_vol10, z_ret5, z_lmv, PIT Shenwan L1 industry dummies (drop-first)] via ridge-stabilized normal equations; residual winsorized 1%/99%. Fallback to raw combination if the solve fails. Output is NaN wherever inputs are missing (no imputation).

Direction assigned: **-1** (higher residualized instability predicted to lower 5d forward open-to-open returns, open(t+6)/open(t+1)-1, paired daily ranks, Newey-West t with lag 10).

## Outcome: evaluation could not be completed (verdict: unidentifiable)

Every `python /evaluate.py` run (3 attempts, including a defensively rewritten factor) returned
`status: execution_error, error_class: ValueError, coverage_status.valid: false, statistics: {}` —
i.e. the trusted harness raised a ValueError before producing any statistics, and per the protocol an errored run is **not archived**, so no days/mean/t10/p exist for any variant (raw vol_amt10, cv20, combination, or residualized). The sandbox withheld all stdout/stderr and file reads, making it impossible to localize the exception (it may sit in the harness data path rather than `compute`, since a minimal no-control variant was also prepared and the error signature was identical across two different factor hashes).

Per the decision table, `unidentifiable` is reserved for broken/unusable evaluation output — exactly this case. This is **not** a null result and **not** falsification: no evidence (positive or negative) about 16-year incremental predictability or post-2021 alpha decay was obtained.

## Why negative evidence may be valid (and why this is not it)

A precise null (e.g. mean ≈ 0 with |t10| < 1.96 on ≥100 days) is valid negative evidence: with ~4000 daily RankIC observations, NW standard errors are small, so absence of |mean IC| ≥ 0.01 at p ≤ 0.05 would genuinely rule out the hypothesized effect size. Falsification proper requires significant opposite-sign evidence. Here, however, there is no estimate at all, so the correct verdict is `unidentifiable`, and the hypothesis remains untested — it should **not** be counted as either support or opposition.

## Limitations

- No archived successful run; `trials` counts evaluate.py attempts (3), of which none produced statistics (errored runs are excluded from the archive's Evaluation Count — reconcile may therefore report a mismatch; the authoritative archived count governs).
- Sub-period splits (2010-2016 / 2017-2021 / 2022-2025) and the raw-vs-residual variant comparison were specified but could not be computed without a working evaluation path.
- Exploratory evidence only; no performance claims are made.
