# Research Notes — sel_bp_lowvol_strat_16y (Tier 4, Value + Low-Vol Composite)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

Assigned direction: **+1** for all variants (higher factor score → higher expected 5-day return).

- **H1 (leg A standalone, `bp`)**: Book-to-Price `1/pb_mrq` (cheapness) has positive 5-day RankIC on the
  CSI500 active universe. Prior expectation: modest (A-share short-horizon value is historically weak,
  IC ~0.00–0.02); risk of "value trap / falling knife" contamination at 5-day horizon.
- **H2 (leg B standalone, `lowvol60`)**: 60-day low realized volatility (`-std(daily ret, 60d)`, direction +1)
  has positive RankIC. Mechanism prior from KB: low_turn60 standalone IC ≈ 0.0407–0.0424 (t≈7.3), so the
  "quiet stocks win" anomaly is verified in this panel; vol60 should be correlated but not identical.
- **H3 (composite, `bp_lowvol`)**: 50/50 cross-sectional rank average of leg A and leg B
  (a) keeps RankIC ≥ max(legs) or close to it, (b) retains significant **incremental** OLS residual IC vs
  size/industry/beta/ret5/vol10/low_turn60 controls, (c) improves TS-CSNet V2 biweekly Top-50 **net**
  performance (Ann_Excess at 1x/2x fees, IR) vs each standalone leg, with ExPost_Beta closer to 1 than the
  pure low-vol leg (KB: pure low-turn leg had Beta 0.675 and weak Top-50 excess +2.24%).
- **Falsification criteria (pre-registered)**: if composite incremental residual IC (vs full controls) is
  insignificant (|t| < 2) or the composite's net 1x-fee Ann_Excess is below the better standalone leg,
  H3 fails → verdict `insufficient` (or report the better leg honestly). Direction will NOT be flipped.

## Experimental log

### Iteration 0 — setup
- Inspected `/data/schema.json`: real 16y panel 2009-01-05 → 2025-12-31, 4130 days × 1681 stocks.
- KB queries: low_turn60 verified strong (IC≈0.042, t≈7.3) but low Beta/weak Top50 excess; low-turn+mom
  composite improved backtest excess (0.0655, IR 0.559) via suppression; liquidity-instability combo
  falsified (turnover 17x, negative net). No prior BP or vol60 evidence in KB → fresh test.

### Implementation (factor.py, causal)
- `bp = 1/pb_mrq` where `pb_mrq > 0`, else NaN; cross-sectional percentile rank per date.
- `vol60 = std of daily hfq_close returns over past 60 days (min_periods=45)`; leg score = `-rank(vol60)`.
- Composite = 0.5·rank(bp) + 0.5·(−rank(vol60)); ranks are per-date (no cross-date lookahead),
  rolling window uses only past data; everything masked to `in_csi500==1 & tradable==1`, NaN elsewhere.
- No shift(-k), no full-sample normalization. `FACTOR_VARIANT` env selects leg for head-to-head evaluation
  (bp | lowvol60 | composite); final factor.py will hard-code the winning variant.

### Iteration 1 — head-to-head receipts (to be filled)
- [pending]

### Strategy backtests (to be filled)
- [pending]

## Decision rationale
- [pending]
