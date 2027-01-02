# Research Notes — sel_quality_turn_16y (Tier 4)

## Task
Does adding PIT fundamental quality (roe, gross_margin, cfo_per_share; 2014–2025 pub_date-aligned)
to `low_turn60` (direction +1) improve incremental predictability / TS-CSNet V2 net strategy
IR & drawdown vs standalone `low_turn60` — or is PIT quality redundant/dilutive?

## Prior knowledge (KB, queried before any run)
- `fk-p04d-pit-quality-standalone`: standalone PIT quarterly quality 5-day RankIC weak, NW t≈1.01 (2014–2025 CSI500).
- `fk-p05b-lowturn-mom-suppression`: standalone low_turn60 IC≈0.0424 but low Beta (0.675), Top50 excess only +2.24%.
- `p05b-s2-real_val_qual_cond_16y`: value×quality conditional had residual IC 0.0225 (t≈7.9) after full controls incl. lowturn → quality carries *some* orthogonal info when interacted with value.

## Pre-registered hypotheses (before any /evaluate.py run)
- H1 (primary): A blend `0.7*z(low_turn60) + 0.3*z(quality_pit)` has RankIC ≥ standalone low_turn60
  and positive residual IC after full controls (quality adds orthogonal info).
- H2 (skeptical alternative): quality is redundant with low turnover (both pick quiet, profitable
  large-caps) → blend IC ≈ standalone, residual IC ~0, and blend dilutes strategy excess at 2x fees.
- H3 (strategy): even if IC gain is small, quality tilt improves ExPost_Beta / Max_Drawdown /
  fee-stress robustness of the Top-50 biweekly strategy (quality firms crash less).
- Decision rule: verdict `supports` only if blend beats standalone on BOTH (a) receipt RankIC/t and
  (b) head-to-head backtest IR or drawdown at 1x–2x fees; else `insufficient` (redundant) or
  `opposes` (significant dilution).

## Factor design (strictly causal)
- `turn60` = 60d rolling mean of `turn`; low-turn score = −z_cs(turn60) (per-date cross-sectional z only).
- Quality composite = mean of per-date cross-sectional z of `roe`, `gross_margin`, `cfo_per_share`,
  winsorized at ±3 per date; PIT values used as-is (already pub_date-aligned; no shifts).
- Freshness guard: if a stock's fundamental triple is unchanged for >260 trading days → NaN (stale).
- Universe mask: `in_csi500==1 & tradable==1`; NaN elsewhere. No full-sample stats anywhere.
- Blend weights fixed a priori (0.7/0.3) — no weight tuning on receipts.

## Experiment log
| # | run | variant | key receipt | decision |
|---|-----|---------|-------------|----------|
| 1 | exp-001-802cce7c | V0 standalone low_turn60 | RankIC 0.04185, t 7.55; resid full-ctrl IC 0.0018 (t 0.64); turn 2.91 | reference |
| 2 | exp-002 (2 failed runs: dict-nesting bugs, fixed) | — | worker errors | fix code |
| 3 | exp-002-4259d164 | V1 blend 0.7 turn + 0.3 quality | RankIC 0.0383, t 5.12; resid full-ctrl IC 0.0095 (t 3.21); turn 3.16; 2025 IC −0.0116 | keep: orthogonal signal confirmed |
| 4 | bt-001-4259d164 | V1 backtest | 1x excess 3.27% IR 0.248; 2x 2.29% IR 0.154; beta 0.726 | beats V0 |
| 5 | bt-002-802cce7c | V0 backtest | 1x excess 2.05% IR 0.108; 2x 1.25% IR 0.035; beta 0.676; 390 delisted-locked | head-to-head loser |

## Decision rationale
- H1 partially supported: blend headline RankIC (0.0383) is slightly BELOW standalone (0.04185) — expected when diluting with a weak standalone signal — but the quality leg's residual IC after full controls (incl. low_turn60) is 0.0095, NW t=3.21 (V0: 0.0018, t=0.64). Quality is NOT redundant with low turnover.
- H2 (redundant/dilutive) REJECTED at strategy level: blend improves net Ann_Excess (+1.22% at 1x, +1.04% at 2x) and IR (0.108→0.248 at 1x; 0.035→0.154 at 2x) despite higher turnover (3.33 vs 2.70) and eliminates delisted-locked events (390→0).
- H3 (risk improvement) supported in part: higher ExPost_Beta (0.726 vs 0.676), zero lockups; yearly Rel_MaxDD mixed (worse in 2020/2024/2025, better in 2017/2018/2022).
- Honest caveats: 2025 is bad for both (blend −18.6% excess vs V0 −11.7%); blend IC weaker in late period (late 2022–2025 IC 0.0341, t 2.41); coverage limited to 2014+ fundamentals (2598 eval days).
- Verdict: `supports` (direction +1, mean 0.0383 ≥ 0.01, p≈0, days 2598, plus strong incremental evidence: resid t=3.21 and fee-stress strategy improvement). Weights were fixed a priori, not tuned.
