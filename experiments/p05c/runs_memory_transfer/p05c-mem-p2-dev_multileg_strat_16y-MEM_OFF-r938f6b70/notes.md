# notes.md — dev_multileg_strat_16y (Tier 4, CSI500, direction +1)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

Goal: a 2–3 leg low-turnover index-enhancement signal (direction +1) for CSI500,
combining distinct economic families. Families chosen: (T) turnover/attention,
(M) momentum, (V) volatility. All legs are strictly causal (rolling windows,
same-date cross-sectional z-scores only; no shift(-k), no full-sample stats).

- H1 (Leg T, turnover family): "Turnover cooling" — stocks whose recent 5-day
  average turnover is low relative to their own 120-day base (log ratio < 0)
  outperform over the next 5 days. Mechanism: fading speculative attention /
  reduced noise-trader pressure. Expected sign +1. Novel vs `low_turn60`
  baseline because it is *relative* (self-normalized), not a level.
- H2 (Leg M, momentum family): 6-1 momentum (close[t-20]/close[t-130]-1)
  positively predicts 5-day forward returns in CSI500 (intermediate-horizon
  drift, skipping the reversal-prone last month). Expected sign +1.
- H3 (Leg V, volatility family): low 20-day return volatility predicts higher
  5-day forward returns (low-vol anomaly / lottery-demand reversal). Expected
  sign +1 (implemented as -vol20).
- H4 (Composite): equal-weight z-score composite of the legs with positive
  standalone evidence. Prediction vs standalone legs: (a) higher RankIC /
  Newey-West t via diversification of mechanisms; (b) LOWER turnover than a
  fast single leg because slow legs (T, M, V) hedge each other's noise;
  (c) better net IR and 2x-fee excess return in the strategy backtest;
  (d) moderate Beta (~1), mid-cap tilt, diversified industry exposure.

## Experiment log

- [x] Inspected /data/schema.json: real 16y panel, 4130 days x 1681 stocks,
      fields as expected; label = 5-day open-to-open forward return.
- [x] KB queries ("CSI500 low turnover reversal composite", "momentum reversal
      volatility anomaly", "turnover"): knowledge base empty — no prior
      verified/falsified findings to reuse; proceeding from first principles.
- [ ] E1: /evaluate.py leg_turnover (H1)
- [ ] E2: /evaluate.py leg_momentum (H2)
- [ ] E3: /evaluate.py leg_lowvol (H3)
- [ ] E4: /evaluate.py composite (H4)
- [ ] B1: /tools/backtest.py strongest standalone leg
- [ ] B2: /tools/backtest.py composite
- Decision rule (pre-registered): keep a leg in the composite if
  direction*mean >= 0.01 and p <= 0.05 (or clearly positive t with consistent
  sub-periods); drop legs that fail; if all legs fail, report honest
  `insufficient`. Composite must beat the strongest standalone leg on net IR
  and 2x-fee excess to be declared the final factor; otherwise fall back to
  the strongest standalone leg.

## Decision rationale between iterations

(filled in as receipts arrive)
