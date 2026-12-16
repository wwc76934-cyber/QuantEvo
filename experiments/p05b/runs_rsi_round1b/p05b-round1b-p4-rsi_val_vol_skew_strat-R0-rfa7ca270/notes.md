# RSI Validation Benchmark — Tier 4: Downside Risk / Return Asymmetry

## Environment facts
- Panel: real 16y, 2009-01-05 .. 2025-12-31, 4130 days, 1681 stocks, CSI500 universe.
- Label: 5-day open-to-open forward return (host-side).
- Baseline controls in receipt: ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry.

## KB context (queried before any eval)
- `low_turn60` standalone: IC 0.04068, NW t 7.31 — the bar to beat incrementally.
- Smoothed low_turn60 (20d): IC 0.03482, lower turnover — smoothing helps net results.
- Liquidity-instability combo falsified post-2021 (decay to t=-0.69); turnover-aware smoothing preferred.
- No prior KB finding on downside semivolatility or skewness → unseen mechanism, worth a clean test.

## Pre-registered hypotheses (before any /evaluate.py run)
- **H1 (downside vol):** Stocks with LOWER downside realized volatility (semideviation of daily
  returns over ~40 trading days) outperform. Mechanism: low-vol anomaly concentrated in crash
  risk; lottery-type demand overprices high-downside-risk names. Operationalized as
  `neg_dvol = -downside_semidev_40d`, direction +1.
- **H2 (skewness):** Stocks with LOWER realized return skewness (40d) outperform
  (`neg_skew = -skew_40d`, direction +1). Mechanism: skewness preference / MAX effect —
  lottery-like upside tails attract overpricing, low-skew names are underpriced.
- **H3 (incremental):** H1/H2 add value BEYOND vol10, low_turn60, size, industry. vol10 is total
  vol; downside-only or asymmetry-only info should survive the OLS residual check in the receipt.
- **H4 (implementation):** A smoothed (20d EMA on the cross-sectional rank) version of the best
  asymmetry factor lowers implied turnover and improves net excess return / max drawdown in the
  TS-CSNet V2 backtest vs the unsmoothed variant.
- Falsification rule: if controlled residual IC ~ 0 (|t| < 2) after vol10/low_turn60/size/industry,
  the honest verdict is `insufficient` — no direction flipping.

## Experimental log
(iterated below as receipts come in)

## Decision rationale
(filled per iteration)
