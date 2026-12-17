# notes.md — sel_downside_beta_16y (Tier 2, Downside Semi-Volatility Incremental Study)

## Pre-registered hypotheses (before any /evaluate.py run)

H1 (primary): Lower trailing 60-day downside semi-volatility (std of negative daily
returns over trailing 60 days, negated; assigned direction +1) predicts HIGHER 5-day
forward returns in 2010–2025 CSI500. Mechanism: lottery/overpricing preference concentrates
in upside-vol names; downside-risk-averse demand leaves low-downside-risk stocks underpriced
(low-vol anomaly, downside-capm flavor).

H2 (incrementality): DSV60 (downside semi-vol) carries information BEYOND the control set
{vol10, low_turn60, log_float_mv, PIT industry_id}. The receipt's cross-sectional OLS
residual IC (controls incl. vol10, low_turn60, log_float_mv, industry_id) is the decisive
incremental metric. Success bar: residual IC same sign, |residual IC| >= ~0.005, and
direction-consistent with p <= 0.05 overall.

H3 (implementation): Industry/size-neutralized DSV60 (residual of cross-sectional regression
on industry dummies + log_float_mv, computed causally per date) should retain most of the raw
signal if the effect is not just a size/industry proxy; if neutralization kills it, the factor
is redundant with size/industry.

H4 (stability): Sub-period ICs (2010–2016 / 2017–2021 / 2022–2025) should be same-sign; KB
warns several 16y factors decayed post-2021 (e.g., liquidity instability t=-0.69 in 2022–25),
so late-period sign flip would downgrade the verdict.

H5 (strategy): If incremental IC holds, TS-CSNet V2 biweekly Top-50 backtest should show
positive Ann_Excess at 1x/2x fees with turnover materially below the ~17x failed combo in KB
(low-vol names turn over slowly; expect turnover benefit).

Decision rules fixed in advance:
- Final factor.py = variant with best (residual IC, then overall IC) among tested variants;
  if raw and neutralized are close, prefer neutralized (more defensible incrementality).
- If residual IC ~ 0 or wrong sign -> verdict insufficient/opposes accordingly; do NOT flip direction.

## Experimental log

### Iteration 1 — raw DSV60
factor.py v1: ret = hfq_close.pct_change(); neg returns only; rolling(60, min_periods=20).std();
factor = -dsv60; masked to in_csi500==1 & tradable==1.
Hypothesis string: "Lower 60d downside semi-vol (neg std of negative daily returns) predicts higher 5d returns"
Run: see receipt R1 in report.md.
