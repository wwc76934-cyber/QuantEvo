# Research Notes — sel_quality_turn_16y (Tier 4, PIT Quality x Low-Turnover Complementarity)

## Pre-registered hypotheses (written BEFORE any evaluate/backtest run)

Assigned direction: **+1** (higher factor score => higher expected 5-day return).

- **H1 (primary)**: Adding PIT fundamental quality (roe, gross_margin, cfo_per_share; pub_date-aligned,
  2014-2025) to `low_turn60` (direction +1) yields a composite with (a) positive RankIC, and
  (b) positive *incremental* cross-sectional OLS residual IC after controlling low_turn60 and other
  baselines, and (c) improves TS-CSNet V2 net strategy IR / drawdown vs standalone low_turn60.
- **H0 (null being tested)**: PIT quality is redundant with low-turnover (both proxy for "boring,
  institutional-held names") or dilutive (quality has weak standalone 5d signal => blending lowers IC
  and adds noise to Top-50 selection).
- **H2 (secondary/mechanism)**: Quality helps most *conditionally*, i.e., among low-turnover names
  (interaction), rather than as an additive blend. KB asset `p05b-s2-real_val_qual_cond_16y` showed a
  value-quality conditional index had strong residual IC after controlling low_turn60 (resid IC 0.0225,
  t=7.86), while standalone PIT quality was weak (t~1.01, KB `fk-p04d`).

## Prior KB evidence (from /tools/kb_query.py)
- `fk-p04d-pit-quality-standalone`: standalone PIT quarterly quality 5d RankIC t~1.01 (weak).
- `p05b-s2-real_val_qual_cond_16y`: value-quality conditional composite IC 0.0314, t=6.45; residual IC
  after full controls incl. low_turn60: 0.0225 (t=7.86) => quality NOT fully redundant when conditioned.
- `fk-p05b-lowturn-mom-suppression`: standalone low_turn60 IC 0.0424, Top50 excess +2.24%, Beta 0.675;
  50/50 blend with skip-mom smooth20: excess 6.55%, IR 0.559.

## Experimental plan (pre-registered)
1. E1: composite v1 = z-blend: 0.7*low_turn60 + 0.3*quality_index (quality = mean of CS ranks of
   roe, gross_margin, cfo_per_share, each PIT, industry-neutralized ranks). Evaluate.
2. E2: standalone low_turn60 receipt + backtest (head-to-head baseline).
3. E3: composite backtest (head-to-head vs E2) under 0x/1x/2x fees.
4. Iterate weight/interaction if evidence supports; else report redundancy honestly.

## Experimental log
- [setup] Read /data/schema.json: real_16y panel 2009-2025, 4130 days x 1681 stocks; PIT fundamentals
  roe/gross_margin/cfo_per_share pub_date-aligned 2014-2025 (NaN before 2014 => composite must degrade
  gracefully to pure low_turn60 when quality missing).
