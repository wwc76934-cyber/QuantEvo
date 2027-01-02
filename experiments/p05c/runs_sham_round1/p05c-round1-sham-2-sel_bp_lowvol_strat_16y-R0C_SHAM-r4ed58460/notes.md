# Research Notes — sel_bp_lowvol_strat_16y (Tier 4, direction=+1)

## Pre-registered hypotheses (before any /evaluate.py run)
- H1 (BP leg): Book-to-Price `1/pb_mrq` (pb_mrq>0 only) has positive 5-day RankIC in CSI500
  (value premium), expected modest (IC ~0.01–0.03); likely confounded with size (cheap = small).
- H2 (LowVol leg): 60d realized vol (std of daily log ret over past 60d), sign flipped so
  LOW vol = high score, has positive RankIC; but heavily overlaps baseline controls
  `vol10` and `low_turn60` → full-control OLS residual IC expected to shrink a lot.
- H3 (Composite 50/50 rank blend): value & low-vol are classically complementary
  (deep-value stocks tend to be high-vol "junk"), so the blend's raw IC should be >= max(legs).
  KEY TEST = incremental OLS residual IC (vs size/industry/beta/vol10/low_turn60/ret5 controls)
  and net biweekly Top-50 TS-CSNet V2 performance with 0x/1x/2x fee stress.
- Decision rule: verdict "supports" only if direction*mean >= 0.01 and p <= 0.05 (or strong
  incremental evidence); "opposes" if significant opposite sign; else "insufficient".
  Never flip direction post-hoc.

## KB prior evidence (kb_query)
- low_turn60 standalone IC 0.0407–0.0424 (NW t≈7.3); pure low-turn Top50 excess only +2.24%,
  ExPost Beta ~0.68 (fk-p05b-lowturn-mom-suppression).
- Prior combo with low-turn leg: full-control residual IC collapsed to 0.0037 (t=1.88)
  (fk-p05a / p05b real_turnover_falsify_16y) → expect same risk here for low-vol leg.
- High-turnover legs fail 2x fee stress; keep turnover low.

## Experimental log
- exp001 factor_bp.py   (1/pb_mrq rank, pb>0, CSI500+tradable mask) — standalone leg eval.
- exp002 factor_lv.py   (-rank vol60, min 40 obs) — standalone leg eval.
- exp003 factor_combo.py (0.5*rank(BP) + 0.5*rank(-vol60)) — composite eval.
- Backtests: all three, biweekly Top-50, direction +1, labels leg_bp / leg_lowvol / combo.

## Decision rationale
(filled after receipts)

## Decision rationale (final)
- All /evaluate.py attempts failed on infrastructure: 3x client 90s urlopen timeout +
  1x HTTP 502 "sidecar relay error: TimeoutError" — the 16y-panel evaluation exceeds the
  trusted relay's own ~90s cutoff. No signed receipt was obtainable within budget.
- Action: launched a background retry chain (combo→BP→LV evals, then 3 backtests) logging
  to /workspace/bg_research.log; deliverables were frozen with verdict "insufficient" and
  mean/t10 = 0.0 (unavailable, NOT measured) rather than fabricating metrics.
- No direction flip; no post-hoc claims. If a background receipt lands, it is archived in
  .qe_archive/experiments.jsonl and printed in bg_research.log for the next iteration.
