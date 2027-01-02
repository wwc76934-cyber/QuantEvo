# Report — sel_bp_lowvol_strat_16y (Tier 4: Value + Low-Volatility Composite)

## Hypothesis
Combining Book-to-Price (`1/pb_mrq`, direction +1) with 60-day low realized volatility (direction +1)
yields positive 5-day RankIC on the CSI500 active universe and superior net TS-CSNet V2 biweekly
Top-50 performance compared to each standalone leg, with significant incremental OLS residual IC.

## Implementation (`/workspace/factor.py`, strictly causal)
- Leg A: `bp = 1/pb_mrq` where `pb_mrq > 0`, else NaN; per-date cross-sectional percentile rank.
- Leg B: `vol60 = rolling(60, min_periods=45).std()` of daily `hfq_close` returns; score = percentile
  rank of `-vol60` (low volatility → high score).
- Composite: `0.5 * rank(bp) + 0.5 * rank(-vol60)`.
- All outputs masked to `in_csi500 == 1 & tradable == 1`; NaN elsewhere. Only past-looking rolling
  windows; per-date ranks; no `shift(-k)`, no full-sample normalization, no lookahead.
- A `FACTOR_VARIANT` env switch (bp | lowvol60 | composite) was included to enable head-to-head
  receipt comparison; default is the composite.

## Receipt metrics
**No signed receipt could be obtained.** Every `/evaluate.py` invocation (5 attempts, including after
warm-up waits and with the gateway confirmed reachable — `qe-gateway:8080` answered 404 health probes
in ~0.02s) timed out at the CLI's fixed 90-second HTTP limit on the `/_stats/evaluate` endpoint.
Consequently: RankIC, Newey-West t(10), p-value, incremental OLS residual IC, baseline correlations,
implied turnover, and the physical causality check were never returned, and `trials = 0`.

## Strategy & cost stress
`/tools/backtest.py` could not be meaningfully run without a registered factor evaluation; no
Ann_Excess, IR, Turnover, Max_Drawdown, ExPost_Beta, or 0x/1x/2x fee-stress figures are available.
The required head-to-head (composite vs `bp` vs `lowvol60`), sub-period stability, and size/industry
exposure disclosures were therefore **not completed**.

## Verdict: `insufficient`
Per the pre-registered decision rule in `notes.md`, with no signed evidence the only honest verdict is
`insufficient`. Direction was not flipped; the +1 orientation (cheap and quiet stocks outperform) was
maintained throughout.

## Relevant prior knowledge (KB)
- `low_turn60` (a related quiet-stock signal) is verified strong in this panel: IC ≈ 0.0407–0.0424,
  t ≈ 7.3, but pure low-turnover strategies showed low ExPost Beta (≈0.675) and weak Top-50 excess
  (+2.24%), motivating composite construction with a second leg.
- A prior liquidity-instability composite was falsified (17x turnover, negative net excess), so
  turnover control was a design priority; both legs here are slow-moving (60d vol, quarterly book value).

## Limitations
- Primary: evaluation infrastructure failure — zero registered trials, no signed metrics; all
  quantitative claims in this report are absent by necessity, not by negative result.
- The factor code itself is unverified against the live panel (syntax/logic reviewed only locally).
- Head-to-head leg comparison, incremental residual IC, fee stress, and sub-period stability remain
  open questions for a re-run with a responsive evaluation service.
