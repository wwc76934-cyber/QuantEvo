# sel_bp_lowvol_strat_16y — Tier 4 Value + Low-Volatility Attribution

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)
Assigned direction: +1 for all variants (higher factor score => higher expected 5-day forward return).

- H1 (standalone value leg): Cross-sectional rank of book-to-price `1/pb_mrq` has positive RankIC on the CSI500 panel. Prior: value alone is noisy at 5-day horizon; expect modest IC.
- H2 (standalone low-vol leg): Negative 60-day realized volatility (`-vol60`, i.e. prefer LOW vol) has positive RankIC. Prior: low-vol anomaly is well documented; but KB shows `vol10` is a baseline control, so incremental value may be limited.
- H3 (composite): Equal-weight average of the cross-sectional ranks of [rank(1/pb_mrq) + rank(-vol60)] beats each standalone leg on RankIC and on net biweekly Top-50 TS-CSNet V2 performance (Ann_Excess at 1x fee), because value and low-vol are weakly correlated and complementary.
- H4 (incremental): The composite retains positive OLS-residual IC after size/industry/beta controls; risk: KB evidence (`real_turnover_falsify_16y`) shows low-vol/low-turn-type signals can collapse to ~0.004 residual IC after full controls.
- H5 (strategy): Composite turnover should be LOW (both legs are slow-moving), so fee stress 0x->2x should degrade results only mildly.

## Experimental log
(to be filled after each signed receipt)

### Eval 1 — composite v1 (rank(1/pb) + rank(-vol60)), direction +1
- Receipt: pending
