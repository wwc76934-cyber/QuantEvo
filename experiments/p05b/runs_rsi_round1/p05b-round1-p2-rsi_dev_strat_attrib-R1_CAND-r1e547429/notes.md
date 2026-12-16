# RSI Dev Benchmark (Tier 4) — Multi-Factor Composite Attribution, CSI500, direction=+1

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**H1 (composite):** A low-turnover 3-component composite for CSI500 enhancement,
direction +1, built from cross-sectionally ranked (per-date, causal) components:

- **C1 VALUE**: earnings yield EP = 1/pe_ttm (pe_ttm>0 only) + book-to-price BP = 1/pb_mrq (pb>0), rank-averaged. Rationale: classic priced style in China small caps; NOT among baseline controls (ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60) → candidate for incremental value. Slow-moving → low turnover.
- **C2 CASH YIELD**: cfo_per_share / hfq_close (operating cash flow yield). Rationale: cash-based quality/value hybrid; KB says standalone PIT quality weak (t≈1.01) but cash-yield conditioning under-explored. Slow-moving.
- **C3 ILLIQUIDITY (Amihud-60)**: rank of −mean(amount/|ret_1d|) over trailing 60 days, i.e. higher signal = more illiquid. Rationale: KB falsified short-horizon liquidity *instability/spikes* (17x turnover, fee-fatal) and suggested 40–60d stability horizons; the Amihud *level* over 60d is a slow signal, distinct from spikes. Not in baseline controls.

Composite = NaN-aware mean of the three per-date cross-sectional percentile ranks (requires ≥1 valid component; 2009–2013 fundamentals are NaN → composite there = C3 only; disclosed).

**Prediction:** each component has positive RankIC (direction +1); composite RankIC ≥ strongest single component; composite implied turnover < 1x-biweekly-relevant thresholds; composite beats strongest component on backtest IR at 1x/2x fees.

**Falsification criteria:** if composite incremental OLS-residual IC ≤ 0 or composite backtest IR ≤ best single component after 1x fees, verdict downgraded; if direction*mean < 0.01 or p > 0.05 → "insufficient".

## Experimental log

| # | file | hypothesis | decision |
|---|------|-----------|----------|
| E1 | comp_value.py | C1 VALUE standalone | pending |
| E2 | comp_cash.py | C2 CASH YIELD standalone | pending |
| E3 | comp_illiq.py | C3 ILLIQUIDITY standalone | pending |
| E4 | factor.py | H1 composite | pending |
| B1–B4 | backtests of the above | fee stress 0x/1x/2x attribution | pending |

## Decision rationale
(to be filled after receipts)
