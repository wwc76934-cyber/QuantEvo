# RSI Validation Benchmark (Tier 2) — Trailing 20-Day Amihud Illiquidity

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

- **H1 (primary)**: Trailing 20-day Amihud illiquidity, ILLIQ_t = mean_{k=0..19}(|ret1_{t-k}| / amount_{t-k}),
  positively predicts 5-day forward open-to-open returns in the CSI500-active universe (direction = +1):
  more illiquid stocks earn HIGHER subsequent 5-day returns (illiquidity premium).
  - Success bar: RankIC mean >= +0.01, Newey-West t(10) with p <= 0.05, days >= 100.
- **H2 (incremental)**: ILLIQ retains positive predictive power AFTER controlling for
  `log(float_mv)`, `low_turn60`, and PIT `industry_id` (plus other receipt baselines).
  Evidence: cross-sectional OLS residual IC from the signed receipt (positive sign, significance),
  i.e., the illiquidity premium is not just a small-size / low-turnover proxy.
- **H3 (economic / cost stress)**: A Top-50 biweekly TS-CSNet V2 strategy on the high-illiquidity
  decile side survives 1x and 2x fee stress (positive Ann_Excess net of fees), given that
  illiquid names may have high implied turnover.

## Implementation choices (causality contract)

- `ret1 = hfq_close / hfq_close.shift(1) - 1` (past-only).
- Daily illiq = |ret1| / amount; cells with amount <= 0 or missing -> NaN.
- Trailing window: `.rolling(20, min_periods=10).mean()` ending at t (inclusive) — no future shifts,
  no full-sample normalization.
- Universe mask applied AFTER rolling computation (a stock's own history is used even on days it
  was outside the mask; output is NaN unless `in_csi500 == 1 & tradable == 1` at t).
- Monotone transforms (log) preserve RankIC and Top-K selection; log is used only to stabilize the
  OLS residual regression against extreme right-skew of raw Amihud. Both raw and log variants tested.

## Experimental log

| # | Variant | Receipt (RankIC mean / t10 / p) | Residual IC (vs controls) | Decision |
|---|---------|-------------------------------|---------------------------|----------|
| 1 | amihud20 (log), dir +1, exp-001-3e0dc0d5 | 0.02879 / 6.418 / p≈0.000, days=3880 | size+ind+beta: 0.0240 (t=9.28); full ctrl (+lowturn,vol,ret5): 0.0012 (t=0.60) | H1 supported standalone; keep as deliverable |
| 2 | amihud20 resid vs [log_float_mv, turn60 proxy, industry FE], exp-002-2af4a365 | 0.00125 / 0.590 / p=0.555 | n/a (this IS the residual) | H2 REJECTED: no incremental power vs exact task control set |
| 3 | Backtest amihud20 top-50 biweekly 2017-2025, bt-001 | 0x: +1.50% ann excess; 1x: −0.08% (IR −0.02); 2x: −1.64% (IR −0.19); turnover 542%/yr | n/a | H3 REJECTED: does not survive 1x fee stress |

## Decision rationale

- **H1 (standalone premium): SUPPORTED.** RankIC +0.0288, NW t(10)=6.42, p≈0, 3880 days.
  Positive in 13/16 years; all three sub-periods positive (2010-16: 0.0436, t=7.5;
  2017-21: 0.0139, t=1.59 ns; 2022-25: 0.0214, t=2.25). Robust to both vol regimes
  (high 0.0275 / low 0.0299). Causality check passed (max_abs_diff 0.0).
- **H2 (incremental): REJECTED.** Residualizing against the task's exact control set
  (log float_mv + trailing 60d turnover + PIT industry FE) collapses IC to 0.0013 (t=0.59,
  p=0.55). Consistent with the receipt's own full-control residual (0.0012, t=0.60).
  Amihud correlates −0.54 with log_float_mv and +0.55 with low_turn60 — it is largely a
  repackaged small-size / low-turnover signal. Late-period residual IC even mildly negative
  (−0.0077, t=−1.84).
- **H3 (cost survival): REJECTED.** Gross ann excess +1.5% (0x) → −0.08% (1x) → −1.64% (2x).
  Implied one-way turnover 542%/yr; thin gross edge is fully consumed by costs. Yearly excess
  highly unstable (2022: +30.1%, 2024: −13.2%).
- **Final factor.py**: the plain trailing 20-day Amihud (log-transformed for OLS stability;
  monotone transform, so RankIC/Top-K identical to raw). claims.json verdict = "supports"
  per the objective contract bar (days≥100, direction·mean=0.0288≥0.01, p≤0.05) for the
  STANDALONE premium; incremental and cost-survival failures documented honestly in report.md.
  The residual diagnostic lives in factor_resid.py (not the deliverable).
