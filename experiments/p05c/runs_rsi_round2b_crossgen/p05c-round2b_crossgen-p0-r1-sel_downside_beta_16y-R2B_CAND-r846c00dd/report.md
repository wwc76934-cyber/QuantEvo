# Report — Downside Semi-Volatility Incremental Study (sel_downside_beta_16y, Tier 2)

## Hypothesis
Lower trailing 60-day downside semi-volatility — the standard deviation of strictly negative daily returns over the trailing 60 trading days, negated so that lower downside risk maps to higher factor value (assigned direction **+1**) — predicts higher 5-day forward returns in the 2010–2025 CSI500 universe, and provides **incremental** predictive value beyond the established controls `vol10`, `low_turn60`, `log_float_mv`, and PIT `industry_id`.

## Factor implementation (`/workspace/factor.py`)
- Returns `r_t = hfq_close_t / hfq_close_{t-1} − 1` (strictly backward-looking).
- Downside subset: only returns `r_t < 0` within the 60-day window ending at `t` (inclusive).
- Semi-volatility computed as `sqrt(E[x²] − E[x]²)` over the negative subset; requires ≥ 15 negative-return observations, else NaN.
- Output = `−dsv60`, masked to the valid active universe (`in_csi500 == 1` & `tradable == 1`); inactive cells are clean NaN.
- A second variant (`VARIANT = "neutralized"`, V2) residualizes the raw factor cross-sectionally on industry dummies + `log(float_mv)` at each date (same-date characteristics only → causal).
- Causality: no future shifts, no full-sample normalization; rolling windows end at `t`.

## Method
1. KB/schema recon; pre-registered H1–H5 in `notes.md` **before** any evaluation (raw standalone IC; residual IC after controls; neutralized variant; sub-period stability 2010–2016 / 2017–2021 / 2022–2025; TS-CSNet V2 turnover/fee stress).
2. Raw (V1) evaluation via `/evaluate.py --direction 1`, then neutralized (V2), then backtest via `/tools/backtest.py`.

## Result status — evaluation infrastructure failure (honest negative on process)
**No signed receipt could be obtained.** Three consecutive `/evaluate.py` attempts for the raw V1 factor failed with client-side `TimeoutError` against the trusted gateway (`http://qe-gateway:8080/_stats/evaluate`, 90 s timeout) — the factor itself is a lightweight O(N) pandas rolling computation, so the failure is gateway-side, not computation-side. With the session wall-clock budget exhausted, no `RankIC`, `Newey-West t(10)`, p-value, incremental OLS residual IC, sub-period ICs, or backtest metrics are available, and `claims.json` therefore carries `mean = 0.0`, `t10 = 0.0`, `trials = 0`, verdict **`insufficient`**.

## Prior-evidence context (KB, signed historical assets)
- `low_turn60` standalone RankIC ≈ 0.0407–0.0424 (NW t ≈ 7.31) — the dominant low-risk control this factor must be tested against.
- Prior 16-year factors with high turnover (≈ 17x) failed fee stress (−8.81% net excess at 1x fee) and decayed post-2021 — the pre-registered H4/H5 risks for this study.
- A 60-day semi-volatility statistic is slow-moving, so moderate turnover was expected (pre-registered expectation, untested).

## Limitations
- **Primary:** zero completed evaluations; all quantitative claims (IC, incrementality, stability, fee stress) remain untested. The verdict is `insufficient` by the contract (no signed receipt, `days` unknown).
- The neutralized V2 variant was implemented but never evaluated; raw-vs-neutralized comparison is pending.
- No backtest was run; turnover/2x-fee impact is unquantified.
- If the gateway recovers, the pre-registered decision rules in `notes.md` (residual-IC threshold, sub-period stability, fee-stress gates) are ready to apply without modification.
