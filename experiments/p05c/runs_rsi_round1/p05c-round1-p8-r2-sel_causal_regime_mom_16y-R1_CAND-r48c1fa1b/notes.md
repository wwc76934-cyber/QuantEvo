# Research Notes — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

Assigned direction: +1 (medium-term skip-momentum winners outperform)
Model/tool budget: 24 steps. Data: real 16y panel 2009-2025, CSI500 universe, 5-day o2o label.

## KB context (queried before any evaluation)
- fk-p05a / fk-p05b: standalone 230-20 skip-momentum IC ≈ 0.0049-0.0054 (t≈0.81) — weak standalone at 5-day horizon,
  BUT orthogonality residual t ≈ 4.08 (suppression vs low_turn60). Momentum's value is incremental, not standalone.
- No prior KB asset tests *strictly causal market-volatility regime gating* of 120-20 skip momentum. Gap = our task.

## Pre-registered hypotheses (BEFORE first evaluate run)
- H1 (baseline): unconditional mom = close.shift(20)/close.shift(120) - 1 has small positive RankIC (direction +1);
  expected weak standalone (KB says ~0.005), possibly significant residual IC after controls.
- H2 (regime gate): momentum profitability is lower in high market-volatility regimes (momentum-crash literature).
  Strictly causal regime definition: market return = cross-sectional mean daily return of active universe;
  vol252 = rolling 252d std of market return; threshold = expanding median of vol252 shifted 1 day (NO full-sample stats).
  Gated variant: mom * 1{vol252 <= causal threshold} (zero in high-vol regime). Prediction: higher IC than H1,
  especially in sub-periods containing 2015 crash / 2018 / 2024 vol spikes.
- H3 (smooth blend): mom * w where w = clip((q75 - vol252)/(q75 - q50), 0, 1) with q50/q75 = expanding (causal)
  quantiles of vol252 (shifted 1d). Smoother than hard gate; prediction: similar or better IC, lower regime-switching noise.
- H4 (vol-scaled momentum, Barroso–Santa-Clara style, causal): mom * (causal_target/vol252) where causal_target =
  expanding median of vol252 (shifted). Prediction: stabilizes IC across regimes without hard zeros.
- Falsification criteria: if gated/blended variants do NOT beat unconditional H1 on RankIC (and residual IC),
  report honestly that causal gating fails; verdict then rests on H1 evidence alone.

## Experimental log (appended after each signed run)
- [run1] factor.py = H1 unconditional mom_120_20. -> evaluate receipt recorded below.
