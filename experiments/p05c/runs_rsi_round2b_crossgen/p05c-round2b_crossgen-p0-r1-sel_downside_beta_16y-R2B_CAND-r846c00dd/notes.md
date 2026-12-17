# Research Notes — sel_downside_beta_16y (Tier 2, Downside Semi-Volatility Incremental Study)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**Assigned direction: +1** (lower 60-day downside semi-volatility predicts HIGHER 5-day returns).

Factor definition (raw, V1):
- daily log/simple return r_t = hfq_close_t / hfq_close_{t-1} - 1 (strictly backward-looking)
- downside set D = {r_t : r_t < 0} within trailing 60 trading days ending at t (inclusive)
- dsv60_t = std(D) (sample std of negative returns only)
- factor = -dsv60 (negated; lower downside risk → higher factor value)
- mask: in_csi500==1 & tradable==1 at date t; require >= 15 valid negative-return obs in window, else NaN
- causality: rolling window ends at t; no shift(-k), no full-sample stats

**H1 (raw standalone):** -dsv60 has positive RankIC vs ret5 over 2010–2025 CSI500 (mean IC >= 0.01, p <= 0.05).
**H2 (incremental):** after cross-sectional controls vol10, low_turn60, log_float_mv, industry_id (receipt OLS residual IC), residual IC remains positive and significant. Given dsv60 is highly correlated with vol10 and low_turn60, incremental value may be small — this is the core question.
**H3 (neutralized variant V2):** industry+size neutralized residual of -dsv60 (cross-sectional regression on industry dummies + log_float_mv at each date, causal since uses only same-date characteristics) retains positive IC; neutralization should reduce size/industry exposure and possibly improve residual IC vs raw.
**H4 (stability):** positive IC in each sub-period (2010–2016, 2017–2021, 2022–2025); watch for post-2021 decay (cf. fk-p05a liquidity-instability decay pattern).
**H5 (backtest):** TS-CSNet V2 biweekly Top-50 turnover low enough that 2x-fee net excess stays positive; dsv60 is a slow-moving 60d statistic so turnover should be moderate.

Decision rules (pre-registered):
- If raw IC positive+significant but residual IC ~0 → verdict hinges on incrementality; report honestly as insufficient if residual IC not significant.
- If neutralized V2 dominates raw V1 on residual IC and stability → final factor.py = V2; else V1.
- Never flip assigned direction.

## Experimental log

### Step 1 — KB + schema recon
- Schema: real_16y panel, 2009-01-05..2025-12-31, 4130 days, 1681 stocks, target = 5-day open-to-open fwd return (host-side).
- KB: low_turn60 standalone IC 0.0407–0.0424 (NW t 7.31) — strongest known control; prior high-turnover factors (17x) failed fees; post-2021 decay is a recurring failure mode.

### Step 2 — V1 raw evaluation
(to be filled with signed receipt)

### Step 3 — V2 industry/size-neutralized evaluation
(to be filled)

### Step 4 — variant checks / sub-period / backtest
(to be filled)
