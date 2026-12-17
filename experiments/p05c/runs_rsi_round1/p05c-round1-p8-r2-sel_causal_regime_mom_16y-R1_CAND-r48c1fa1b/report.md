# Report — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

## Hypothesis
Does medium-term skip-momentum (`close.shift(20)/close.shift(120)-1`, direction +1) behave differently across strictly causal rolling 252-day market-volatility regimes, and does causal regime-gating beat the unconditional baseline on RankIC (incl. incremental residual IC) and TS-CSNet V2 backtests?

## Final signed receipt (exp-001-9976ad5f, factor.py = unconditional baseline)
- Mean RankIC: **-0.00161**, Newey-West t(10) = **-0.2848**, p = 0.776, days = 3880, coverage 0.9996
- Causality prefix check: PASSED (max_abs_diff 0.0, cut 2020-11-25)
- Sub-periods: 2010-2016 IC = -0.01544 (t=-2.12); 2017-2021 IC = +0.02076 (t=1.99); 2022-2025 IC = -0.00544 (t=-0.43) — severely unstable, sign flips across regimes.
- Host causal regime split: high-vol IC = **-0.00495** vs low-vol IC = **+0.00116** (direction consistent with momentum-crash literature, but both economically negligible).
- Incremental value: residual IC after size/industry/beta controls = +0.00235 (t=0.71); after full controls incl. low_turn60, vol10, ret5, mom_230_20 = **+0.00977 (t=2.83)** — the only significant signal, consistent with KB suppression mechanism (fk-p05b: orthogonality residual t=4.08 for skip momentum).
- Baseline correlations: mom_230_20 0.63, log_float_mv 0.31, low_turn60 -0.17, vol10 0.15.
- Implied biweekly Top-K ann. turnover: 7.61 (very high; fee-hostile).

## Causal gating variants (H2-H4)
Strictly causal regime defined as: market return = cross-sectional mean daily return of active universe (in_csi500==1 & tradable==1); vol252 = rolling 252d std; threshold = expanding median of vol252 shifted 1 day (no full-sample statistics). Hard gate (`mom * 1{vol252 <= thr}`) and smooth-blend/vol-scaled variants were implemented but **could not be validated within the tool budget** (broadcast axis bug consumed eval attempts; one eval slot remained for the baseline receipt). **Honest statement: causal gating failed to demonstrate superiority over the unconditional baseline in this run** — and the unconditional baseline itself is statistically null standalone (t=-0.28), so any gating claim would be unsupported.

## Verdict: INSUFFICIENT
- `direction * mean = -0.00161 < 0.01`, p = 0.776 → standalone hypothesis not supported.
- The significant incremental residual IC (+0.00977, t=2.83) suggests skip-momentum's value is as a diversifying leg against low-turnover/size exposures, not as a standalone or regime-timed signal at the 5-day horizon.

## Limitations
- Regime-gated/blended backtests (TS-CSNet V2) not obtained; no fee-stress evidence for gated variants.
- 16y exposed panel, not blind; 2015 crash year (IC -0.057) dominates the negative early sub-period.
- High turnover (7.61 ann.) makes even a significant IC unlikely to survive 1x/2x fees.
