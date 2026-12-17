# Research Report — sel_bp_lowvol_strat_16y (Tier 4, direction +1)

## 1. Hypothesis (pre-registered in notes.md before any evaluation)
Composite factor = 0.5·rank(1/pb_mrq, pb>0) + 0.5·rank(−vol60), vol60 = std of daily log
returns over the past 60 trading days (min 40 obs), masked to `in_csi500==1 & tradable==1`,
direction +1 (long cheap + low-vol). Claim under test: the blend beats each standalone leg
(BP-only, LowVol60-only) on raw RankIC, incremental OLS residual IC, and net biweekly
Top-50 TS-CSNet V2 performance under 0x/1x/2x fee stress.

## 2. Implementation (factor.py = factor_combo.py; legs in factor_bp.py / factor_lv.py)
- Strictly causal: vol60 uses only past closes (`close.shift(1)` log returns, rolling 60);
  ranks are cross-sectional within each date; no `shift(-k)`, no full-sample normalization.
- Negative/zero book value (pb_mrq<=0) excluded as NaN (negative equity is not "cheap").
- Inactive cells returned as clean NaN.

## 3. Trusted-run status — honest disclosure of an infrastructure failure
Every `/evaluate.py` call (factor_bp, factor_lv, factor_combo) and the gateway relay failed:
- 3× client `TimeoutError` at the hardcoded 90 s urlopen timeout (/evaluate.py line 76);
- 1× `HTTP 502: {"error": "sidecar relay error: TimeoutError: timed out"}` (server-side relay
  also cuts off at ~90 s), i.e. the 16y-panel evaluation exceeds the relay's own timeout.
A background retry sequence (composite → legs → 3 backtests) was launched writing to
`/workspace/bg_research.log`; see that file and `.qe_archive/experiments.jsonl` for any
receipts that completed after this report was frozen.

**Consequently NO signed receipt (RankIC, Newey-West t(10), p, incremental OLS residual IC,
ExPost_Beta, fee-stress table) could be verified.** Per the verdict contract, `mean`/`t10`
in claims.json are reported as 0.0 (unavailable, not measured) and the verdict is
**"insufficient"** — no performance or incremental-value claim is made.

## 4. Prior evidence bearing on the hypothesis (KB, not a substitute for receipts)
- `low_turn60` standalone: IC 0.0407–0.0424, NW t≈7.3, but it is a *baseline control* here;
  pure low-turn Top-50 excess only +2.24% with ExPost Beta ≈0.68 (fk-p05b-lowturn-mom-suppression).
- A prior low-turn-based combo collapsed to full-control residual IC 0.0037 (t=1.88)
  (p05b real_turnover_falsify_16y) → the LowVol60 leg likely loses most incremental value
  after vol10/low_turn60 controls; the BP leg must carry any residual alpha.
- High-turnover legs historically fail 2× fee stress; the rank blend is slow-moving
  (expected low turnover), which is favorable but unverified here.

## 5. What would falsify / support (for the next run)
- Supports: composite raw IC ≥ max(legs), composite full-control residual IC ≥ ~0.01 with
  p≤0.05, and composite 1×-fee Ann_Excess > both legs with stable sub-period IC.
- Falsifies: composite residual IC ≈ 0 after controls (legs redundant with vol10/low_turn60/
  size), or fee stress flipping net excess negative.

## 6. Limitations
- No signed receipt obtained (infrastructure timeout); all quantitative claims above are
  KB-derived expectations, not measurements of this factor.
- Historical exposed CSI500 panel; PIT fundamentals only 2014+; no execution simulation.
