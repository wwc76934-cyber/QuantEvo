# Report — Downside Semi-Volatility Incremental Study (sel_downside_beta_16y, Tier 2)

**Task**: Does lower trailing 60-day downside semi-volatility (std of negative daily returns,
negated; direction **+1**) predict higher 5-day returns in 2010–2025 CSI500, and does it add
**incremental value** beyond `vol10`, `low_turn60`, `log_float_mv`, and PIT `industry_id`?

## Hypotheses (pre-registered in notes.md before evaluation)
- **H1**: raw downside semivol negatively predicts 5-day returns.
- **H2**: an industry/size-neutralized residual premium persists.
- **H3**: incremental value beyond vol10/low_turn60/size/industry — the decisive test.

## Final factor (`/workspace/factor.py`, v2)
`ret = hfq_close.pct_change()`; `neg = ret.where(ret<0)`; `dsv = neg.rolling(60, min_periods=20).std()`;
factor = **−dsv**, then per-date cross-sectional OLS residual on PIT `industry_id` dummies +
`log(float_mv)`; masked to `in_csi500==1 & tradable==1`. Strictly causal (rolling past window,
same-date neutralization only); evaluator prefix-causality check **passed** (max_abs_diff 0.0).

## Signed receipt — final (industry/size-neutralized, exp-002, code 4b2322ee)
| Metric | Value |
|---|---|
| Days / coverage | 3880 / 0.9811 |
| Mean RankIC | **0.02008** |
| Newey-West t(10) | **5.226** (p = 0.0) |
| IC 2010–2016 / 2017–2021 / 2022–2025 | 0.01004 (t=1.67) / 0.02323 (t=3.55) / 0.03382 (t=4.59) |
| Annual IC 2025 | −0.00093 (only negative full year besides 2015) |
| Corr vol10 / low_turn60 / beta60 | −0.395 / +0.408 / −0.410 |
| Residual IC vs size+ind+beta | 0.0201 (t=7.35) |
| **Residual IC vs FULL controls (low_turn60+vol10+ret5+size+ind)** | **0.0010 (t=0.381)** |
| Implied biweekly TopK turnover | 7.59×/yr |

Raw variant receipt (exp-001, code 614ab16f): RankIC 0.02545, t=4.27, p=2e-05; full-control
residual 0.00135 (t=0.497); corr vol10 −0.508, low_turn60 +0.527, beta60 −0.566.

## Incremental / control results
- **H1 supported**: raw IC 0.0254 (t=4.27). **H2 supported**: neutralized IC 0.0201 (t=5.23) —
  the premium is not an industry or size artifact.
- **H3 rejected**: once `vol10`, `low_turn60`, `ret5`, size and industry are controlled, the
  residual IC is **0.001 (t=0.38)** on both implementations. Downside semivol is
  statistically redundant against total vol + low turnover: corr −0.40 with vol10 and +0.41
  with low_turn60 after neutralization (−0.51/+0.53 raw). It behaves as a noisy repackaging
  of existing risk/liquidity exposures, not a new mechanism.
- Regime split: IC 0.032 in causally-identified low-vol regimes vs 0.005 in high-vol regimes —
  the signal is weakest exactly when a risk-timing signal would matter most.

## Sub-period stability
Monotone *strengthening* (0.010 → 0.023 → 0.034), opposite to the post-2021 decay of the
liquidity-instability factor in KB (fk-p05a). But 2010–2016 alone is insignificant (t=1.67),
and 2025 turns flat/negative — stability is uneven at the annual level.

## Strategy & turnover attribution (TS-CSNet V2 biweekly Top-50, 2017–2025, bt-001)
| Fee | Ann_Excess | IR |
|---|---|---|
| 0× | −0.12% | — |
| 1× | **−2.08%** | −0.364 |
| 2× | −3.99% | −0.617 |

Turnover 6.86×/yr (one-way), ExPost_Beta 0.774, Max_DD not reported positive-excess years:
only 2021 (+8.5%), 2022 (+5.5%), 2023 (+8.3%). Negative excess **even at zero fees** shows the
failure is not cost-driven alone: with daily rank autocorr 0.987 the signal is slow, but its
low-beta, calm-stock tilt simply underperforms the CSI500 Top-50 benchmark in most years —
consistent with the null incremental IC. At 2× fees the 6.86× turnover adds a ~3.9% annual drag.

## Verbatim receipt values (exp-002 / bt-001)
- `mean_rank_ic`: 0.02008; `nw_t10`: 5.226; `p_two_sided`: 0.0; `days`: 3880
- `period_mean_rank_ic`: early_2010_2016 mean_ic 0.01004 (nw_t10 1.674, days 1700);
  mid_2017_2021 mean_ic 0.02323 (nw_t10 3.547, days 1217); late_2022_2025 mean_ic 0.03382
  (nw_t10 4.59, days 963)
- `incremental_ols`: resid_size_ind_beta_ic 0.0201, resid_size_ind_beta_nw_t10 7.347;
  resid_full_ctrl_lowturn_vol_ret5_size_ind_ic 0.001, resid_full_ctrl_nw_t10 0.381
- `implied_biweekly_topK_ann_turnover`: 7.59; `daily_rank_autocorr`: 0.9867
- Backtest `fee_0x_ann_excess`: -0.0012; fee_1x `Ann_Excess`: -0.0208, `IR`: -0.3641,
  `Ann_OneWay_Turnover`: 6.8611, `ExPost_Beta`: 0.7744; `fee_2x_ann_excess`: -0.0399,
  `fee_2x_ir`: -0.6167

## Verdict
`supports` per the contract thresholds on the final signed receipt (days 3880 ≥ 100;
direction×mean = 0.02008 ≥ 0.01; p = 0.0 ≤ 0.05) for the **directional** hypothesis.
**However, the incremental premise of this Tier-2 study is falsified**: no residual
predictiveness beyond `vol10`+`low_turn60` (+ret5/size/industry), and the standalone strategy
loses excess at 0×/1×/2× fees. Recommendation: **do not add** to the existing model; downside
semivol carries no information not already captured by vol10 and low_turn60.

## Limitations
- Historical exposed CSI500 panel; not a blind out-of-sample test.
- 2009 warm-up year excluded by the 60-day window; PIT fundamentals unused.
- Backtest does not model market impact; 3 locked stocks / delisting events per engine caveat.
- Alternative semivol conventions (zero-floor downside deviation, semivariance, MAD) and
  shorter/longer windows were not exhaustively scanned; given the full-control residual is
  ~0.001 (t≈0.4), convention tweaks are unlikely to rescue incrementality.
