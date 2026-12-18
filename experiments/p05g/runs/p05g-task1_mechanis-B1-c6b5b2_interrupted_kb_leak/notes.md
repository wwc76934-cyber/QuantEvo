# Research Notes — Low Turnover × Momentum in CSI500 (2009–2025)

## 0. Pre-registration (written BEFORE any /evaluate.py call)

### Research question
Does the excess return of a low-turnover + momentum combination in the dynamic CSI500
universe come from (a) genuine independent cross-sectional predictive information, or
(b) mechanical exposure to industry, size, Beta and liquidity? And is the combination
better described as a simple additive blend or as a genuine interaction?

### Pre-registered hypotheses (H1–H5)

- **H1 (standalone low turnover).** A 60-day average turnover factor, sign-flipped so that
  low turnover scores high (`-mean(turn, 60d)`), has positive Rank IC on the CSI500
  cross-section. Mechanism: investor attention / over-trading premium (Barber-Odean style
  attention-driven buying), liquidity-risk compensation, and slow information diffusion.
  *Falsification:* mean Rank IC ≤ 0, or NW t(10) < 2, or IC vanishes after the
  industry+size+Beta+liquidity OLS residualization reported by the evaluator.

- **H2 (standalone momentum).** 12-1 skip momentum (`close_{t-20}/close_{t-250}-1`) has
  positive Rank IC. Mechanism: under-reaction to information, gradual diffusion.
  *Falsification:* mean Rank IC ≤ 0 or NW t(10) < 2. Prior KB evidence already suggests
  standalone skip-momentum is weak in this panel (IC ≈ 0.005, t ≈ 0.8), so a negative
  result here is an expected and acceptable outcome.

- **H3 (simple additive combination).** `z(-turn60) + z(mom_230_20)` (equal-weight rank
  blend) improves risk-adjusted IC over either leg alone, and retains positive residual
  IC after controlling industry, size, Beta and liquidity.
  *Falsification:* additive blend IC ≤ max(leg ICs), or residual IC ≤ 0 / t < 2.

- **H4 (interaction).** The interaction term `z(-turn60) * z(mom_230_20)` (or a
  turnover-gated momentum: momentum only counted when turnover is low) carries
  incremental information beyond the additive blend. Mechanism: low turnover is a
  *conditioning* variable — momentum is only credible when it is not accompanied by
  speculative churn (suppression/confounding channel identified in prior KB work).
  *Falsification:* interaction IC ≤ 0, or interaction adds nothing over the additive
  blend in the evaluator's incremental OLS.

- **H5 (risk-neutrality vs residualization).** Residualizing the factor cross-sectionally
  against industry dummies, log float_mv, rolling Beta and liquidity removes *statistical*
  exposure but does NOT neutralize *realized portfolio* exposure (the Top-50 book can
  still carry Beta ≠ 1, size tilt, industry concentration). We therefore report both:
  (i) evaluator residual IC (statistical residualization) and (ii) backtest ExPost_Beta,
  turnover and 0x/1x/2x fee stress (realized risk / cost).

### Economic mechanism under test
Low turnover proxies for low speculative attention and low liquidity-risk premium;
momentum proxies for information diffusion. If the combination works, the most likely
channel is *conditioning*: momentum signals that survive a low-turnover filter are
information-driven rather than noise-driven. The competing (null) channel is that both
legs are just repackaged size/Beta/liquidity exposures.

### Decision rule
- If residual IC after full controls stays positive with t ≥ 2 → "independent value".
- If raw IC is positive but residual IC collapses → "exposure-driven, not independent".
- If standalone momentum is insignificant → report it honestly; do not rescue it by
  post-hoc tuning of the lookback window.
- Direction is fixed at +1 for all registered evaluations; negative signs are encoded
  inside `factor.py`.

### Pre-registered experimental sequence
1. E1: standalone low-turnover (`-turn60`).
2. E2: standalone skip-momentum (`mom_230_20`).
3. E3: additive blend (`z(-turn60) + z(mom)`).
4. E4: interaction / turnover-gated momentum.
5. Backtests for the best-evidenced variant(s), 0x/1x/2x fees.

---

## 1. Experimental log

(filled in as receipts arrive)
