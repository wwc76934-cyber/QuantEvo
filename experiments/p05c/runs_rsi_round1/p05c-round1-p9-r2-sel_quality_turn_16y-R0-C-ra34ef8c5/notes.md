# Research Notes — sel_quality_turn_16y (Tier 4, PIT Quality × Low-Turnover Complementarity)

Assigned direction: **+1** (higher factor value → higher expected 5d return).
Panel: real_16y (2009–2025, 1681 stocks, 4130 days). PIT fundamentals (roe, gross_margin, cfo_per_share) are pub_date-aligned, available 2014–2025.

## Pre-registered hypotheses (before any /evaluate.py run)

- **H1 (baseline replication):** Standalone `low_turn60` (direction +1, = −60d mean turnover) has positive RankIC ~0.04 (KB: 0.0424, t≈7.3) but weak Top50 net excess (~+2.2%, low beta 0.675).
- **H2 (quality standalone):** A PIT quality composite Q = mean of per-date cross-sectional ranks of `roe`, `gross_margin`, `cfo_per_share` has positive raw RankIC. Its **incremental OLS residual IC controlling low_turn60** is the key redundancy test: |t| ≥ 2 ⇒ complementary; else redundant.
- **H3 (blend):** F = 0.5·rank(−turn60) + 0.5·rank(Q) improves mean RankIC and/or TS-CSNet V2 net IR/drawdown vs standalone low_turn60. Risk: quality legs add turnover and dilute the strong liquidity signal (cf. fk-p05a liquidity-instability falsification; fk-p04d ridge turnover failure).
- **H4 (a priori falsification risk):** PIT quality in CSI500 may be redundant with low turnover (both proxy for "boring, large, institutional-held" names) → blend IC ≤ standalone IC.

Decision rule: pick the variant with best (mean RankIC, incremental OLS t, then backtest IR/MaxDD at 1x fee). Never flip direction.

## Experimental log

| # | Variant | File | Receipt (mean, t10, p) | Incremental OLS | Decision |
|---|---------|------|------------------------|-----------------|----------|
| E1 | standalone low_turn60 | f_lt.py | pending | pending | baseline |
| E2 | quality composite alone | f_quality.py | pending | pending | redundancy test |
| E3 | 50/50 blend | f_blend.py | pending | pending | head-to-head |
