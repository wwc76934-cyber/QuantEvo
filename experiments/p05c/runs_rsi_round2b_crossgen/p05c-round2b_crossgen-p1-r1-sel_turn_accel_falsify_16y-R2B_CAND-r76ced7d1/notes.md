# notes.md — sel_turn_accel_falsify_16y (Tier 3, Active Falsification)

## Pre-registered hypotheses (BEFORE any /evaluate.py run)

- **H1 (assigned, direction +1):** Short-term turnover acceleration
  `accel = turn.rolling(5).mean() / turn.rolling(20).mean()` (both windows strictly
  backward-looking, ending at t) positively predicts 5-day forward open-to-open returns
  in the CSI500 active universe (in_csi500==1 & tradable==1).
  Success criterion (supports): days>=100, direction*mean RankIC >= 0.01, p<=0.05,
  and positive residual/incremental IC after controls, and strategy survives fees.
- **H0 (falsification prior, from KB):** KB assets fk-p05b / fk-p05a-lowturn-vs-momentum-decomp
  show `low_turn60` standalone IC ≈ +0.041–0.042 (NW t ≈ 7.3): LOW turnover levels predict
  HIGHER returns in CSI500. If turnover *acceleration* inherits this level effect with
  opposite sign, we expect direction*mean <= -0.01 with p<=0.05 → honest `opposes` verdict.
  We will NOT flip direction post-hoc.
- **H2 (confounding):** Any apparent alpha of `accel` may be confounded with
  `low_turn60` (turnover level) and `vol10` (short-term volatility, which correlates
  with turnover spikes). Test via receipt baseline correlations + cross-sectional
  OLS residual IC. If residual IC collapses to ~0, the signal is redundant.
- **H3 (turnover drag):** A turnover-acceleration signal flips frequently (5d/20d ratio),
  implying high strategy turnover; even if gross IC were positive, 1x/2x fee stress may
  erase it. Test via /tools/backtest.py 0x/1x/2x.

## Experimental log

### Iteration 1 — raw pre-registered factor
- factor.py v1: `accel = ma5(turn)/ma20(turn)`, causal rolling means, masked to
  active universe, NaN elsewhere. No normalization, no shifts.
- evaluate --direction 1 → receipt recorded below.

### Iteration 2 — (planned) controlled/diagnostic variant
- Residualize accel against turnover level (60d mean of turn, the low_turn60 mechanism)
  and vol10 proxy to test H2 incrementality; also inspect sub-period stability.

## Receipts (exact, signed)

(to be filled after each run)
