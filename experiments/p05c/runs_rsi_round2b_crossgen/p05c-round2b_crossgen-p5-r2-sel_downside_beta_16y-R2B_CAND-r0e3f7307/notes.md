# Research Notes — sel_downside_beta_16y (Tier 2, Downside Semi-Volatility Incremental Study)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**H1 (primary):** Trailing 60-day downside semi-volatility of daily returns, negated
(`factor = -downside_semi_vol_60d`), positively predicts 5-day forward open-to-open returns
in 2010–2025 CSI500 (assigned direction = +1: LOWER downside risk → HIGHER future returns).
Mechanism: downside semivariance captures crash-risk aversion / lottery-preference
underpricing that symmetric vol10 dilutes; low downside-risk stocks should earn a
premium cross-sectionally at short horizons.

**H2 (incremental):** The effect survives controls `vol10`, `low_turn60`, `log_float_mv`,
PIT `industry_id` (cross-sectional OLS residual IC in receipt must remain positive with
p <= 0.05). Risk: downside semivol is highly correlated with vol10; incremental value may
vanish (prior KB: liquidity-instability factor decayed to t=-0.69 after controls).

**H3 (implementation):** Industry/size-neutralized variant (residualizing on industry
dummies + log float mv via expanding/rolling causal cross-sectional regression) should
improve stability vs raw, without inflating turnover.

**H4 (costs):** TS-CSNet V2 biweekly Top-50 backtest must keep positive Ann_Excess at 1x
and 2x fees; target one-way turnover <= ~6x/yr (KB falsifications: >6.4x turnover fails 2x fees).

**Falsification criteria (pre-registered):** If residual (controlled) IC t < 2 or
direction*mean < 0.01 → verdict `insufficient`. If significant opposite sign → `opposes`.
Never flip direction.

## Experimental log

### Exp 1 — Raw downside semivariance (canonical semideviation)
Definition: daily returns r = hfq_close.pct_change(); downside series min(r,0);
factor = -sqrt(60d rolling mean of min(r,0)^2) *not* annualized; masked to
in_csi500==1 & tradable==1; NaN if <30 valid downside observations in window.
Result: (pending)
