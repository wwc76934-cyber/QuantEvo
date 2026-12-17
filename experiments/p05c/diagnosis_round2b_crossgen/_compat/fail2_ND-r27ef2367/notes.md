# Research Notes — sel_downside_beta_16y (Tier 2: Downside Semi-Volatility Incremental Study)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**H1 (primary):** Lower trailing 60-day downside semi-volatility (std of negative daily
close-to-close returns over the past 60 trading days, factor = -dsvol, assigned direction +1)
positively predicts 5-day open-to-open forward returns in the 2010-2025 CSI500 universe.

**H2 (incremental):** The predictive content of downside semi-volatility is NOT fully
subsumed by the baseline controls `vol10` (total short-term vol), `low_turn60`, `log_float_mv`,
and PIT `industry_id`. If downside semivol only re-packages total vol, the receipt's
cross-sectional OLS residual IC should collapse to ~0.

**H3 (neutralization):** An industry/size-neutralized implementation (per-date cross-sectional
regression residual on log_float_mv + industry dummies) retains a positive residual IC; if the
raw signal is mostly a size/industry proxy, neutralization should kill it.

**H4 (stability):** Given KB evidence (fk-p05a: a volatility-linked liquidity factor decayed
monotonically to t=-0.69 in 2022-2025 and failed after fees), I expect possible late-sample
decay; I will check sub-period ICs and only claim robustness if the sign is stable.

**Falsification criteria (pre-registered):**
- If residual IC (vs vol10/low_turn60/size/industry) has |t| < 2 or direction*mean < 0.01 → verdict `insufficient`.
- If significant opposite-sign evidence → verdict `opposes` (no direction flipping).
- If raw IC is strong but residual IC ~0 → downgrade claim to "redundant with vol10" → `insufficient` for the incremental hypothesis.

## Experimental log

### Step 1 — Data/schema check
- Panel: real_16y, 2009-01-05 → 2025-12-31, 4130 days x 1681 stocks. Target = 5-day open-to-open fwd return (host-side).
- KB check: low_turn60 standalone IC ≈ 0.041-0.042 (t≈7.3) is the dominant low-risk baseline in this universe; prior vol-linked combo decayed post-2021 and failed 1x fees at 17x turnover. Backtest turnover is therefore a first-class concern.

### Step 2 — Factor implementation (raw)
- `ret = hfq_close.pct_change()`; keep only negative returns (`ret.where(ret<0)`); rolling std over trailing 60 trading days (min 30 negative-return observations); factor = -dsvol; masked to `in_csi500==1 & tradable==1`.
- Strictly causal: rolling window uses only past-and-current data; no full-sample stats; no shift(-k).

### Step 3 — Evaluate raw → then neutralized variant (per-date cross-sectional OLS residual on log_float_mv + industry dummies), compare, pick final.

(Results appended below after signed receipts.)
