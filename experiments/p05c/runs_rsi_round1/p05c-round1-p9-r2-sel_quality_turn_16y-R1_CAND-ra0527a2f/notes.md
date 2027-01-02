# Research Notes — sel_quality_turn_16y (Tier 4, PIT Quality x Low-Turnover Complementarity)

## Assigned direction: +1 (higher factor value => higher expected 5d return)

## Background (from KB)
- `low_turn60` standalone: RankIC ~0.0407-0.0424, NW t ~7.3; standalone Top50 excess only ~+2.24%, Beta ~0.675.
- Standalone PIT quarterly quality (roe/gross_margin/cfo_per_share) at 5-day horizon: exploratory NW t ~1.01 (weak, fk-p04d-pit-quality-standalone).
- Prior conditional value-quality study (p05b-s2-real_val_qual_cond_16y): mean RankIC 0.0314 (t=6.45); residual IC after full controls incl. low_turn60 = 0.0225 (t=7.86) => conditional quality/value retained incremental info over low_turn60 in that study.
- Open question here: does adding PIT quality to low_turn60 improve IC / net strategy IR & drawdown, or is it redundant/dilutive?

## Pre-registered hypotheses (before any evaluate.py run)
- H1 (additive blend): F = z(-mean(turn,60)) + 0.5 * z(quality), quality = mean of cross-sectional z-scores of PIT roe, gross_margin, cfo_per_share (each per-date, NaN-aware).
  Prediction: IC slightly below pure low_turn60 (quality is weak standalone) but higher residual IC after controls; strategy IR improves if quality tilts toward stable winners.
- H2 (interaction/conditional): quality matters more among low-turnover names: F = z(-turn60) * (1 + 0.5*z(quality)) or rank-product. Prediction: preserves low_turn60 signal, breaks ties with quality.
- H3 (orthogonal quality tilt): residualize quality vs low_turn60/size/industry per date, add small weight. Prediction: small positive residual IC if quality is not redundant.
- Falsification criteria: if composite IC < standalone low_turn60 IC AND residual-vs-lowturn IC insignificant (|t|<2), declare PIT quality redundant/dilutive for this horizon.

## PIT causality rules adopted
- Fundamentals are pub_date-aligned PIT quarterly (2014-2025). Use value as of date t only (already PIT); additionally shift(1) guard is NOT needed if panel is pub-date aligned, but we only use past-published values via forward-fill of last published observation; no shift(-k), no full-sample stats. All normalization is per-date cross-sectional (causal).
- Pre-2014 (no fundamentals): quality z set to NaN; composite falls back to pure low_turn60 z (neutral quality), so factor stays defined over full panel; IC sub-periods will show whether 2014+ blend helps or hurts.

## Experimental log
(to be filled after each signed receipt)
