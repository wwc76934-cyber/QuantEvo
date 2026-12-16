# Report — Is Short-Term Reversal Conditional on Liquidity Instability or Volatility Regimes?

## Question and hypothesis

Research question: whether 5-day short-term price reversal in the member-only CSI500 panel
(2022–2023, 484 dates × 729 instruments) is conditional on liquidity instability or volatility
regimes. Assigned direction: **+1** — higher signal must predict HIGHER 5-day forward returns
(open(t+6)/open(t+1) − 1).

Pre-registered hypothesis (H1): past 5-day losers outperform (reversal), i.e. signal = −ret5
carries positive RankIC in the assigned direction. Refinement hypotheses: this effect is
stronger (a) in high-volatility stocks, (b) in liquidity-unstable stocks, (c) on high
market-volatility days.

## What was run (4 trials, 5 archived evaluation runs)

| Trial | Signal | Days | Mean RankIC | NW t(10) | p | Outcome |
|---|---|---|---|---|---|---|
| 1 (H1) | −ret5 | 473 | +0.0109 | 0.90 | 0.37 | ns, weak positive |
| 2 (H2) | rank(−ret5)×rank(vol20) | 468 | −0.0209 | −1.47 | 0.14 | ns, negative |
| 3 (H3) | rank(−ret5)×rank(CV(amount,20d)) | 469 | −0.0012 | −0.12 | 0.90 | ns, zero |
| 4 (H4) | −ret5 gated to high market-vol days (causal) | 149 | +0.0166 | 0.77 | 0.44 | ns, coverage invalid |

Final submitted factor: the H1 baseline (exp-005 reproduces exp-001 exactly: mean +0.01091,
t10 0.9031, p 0.366).

## Conclusion: INSUFFICIENT (verdict in claims.json)

The data do **not** provide statistically significant evidence that short-term reversal —
plain or conditional on volatility/liquidity regimes — predicts higher 5-day forward returns
in the assigned direction. Requirements for directional evidence (≥100 days, |mean| ≥ 0.01,
p ≤ 0.05) were not met by any trial.

Key findings from the independent statistics:

1. **Baseline reversal is weak and unstable.** Mean IC +0.0109 with t ≈ 0.9; the annual split
   shows +0.0256 in 2022 but −0.0038 in 2023, so even the point estimate does not replicate
   across the two years of the panel.
2. **Stock-level conditioning fails.** Scaling reversal by stock volatility rank flips the IC
   negative (−0.021); scaling by liquidity instability (CV of amount) zeroes it out. The
   hypothesis that reversal concentrates in volatile or liquidity-unstable *stocks* is not
   supported — if anything the opposite, though not significantly.
3. **Market-day regime conditioning fails operationally.** The harness's descriptive split
   (reversal IC +0.0245 on high-vol days vs −0.0056 on low-vol days) looked promising, but a
   causal, decision-time-computable gate (20d market vol above trailing 120d median) yields
   only +0.0166 over 149 days with t ≈ 0.8. Because daily RankIC is invariant to per-day
   scaling, gating is the *only* way to express a day-level regime in this metric — and it
   does not clear the bar. The descriptive regime gap is within sampling noise.
4. **No incremental value.** Every conditional variant performed worse than or equal to the
   plain baseline, so the conditioning adds nothing beyond the (already insignificant) reversal.

## Why this negative evidence is valid

* **Pre-registration and fixed direction.** H1 and the +1 direction were fixed before the first
  evaluation; the direction was never flipped after seeing results, and Trial 2's negative
  t-statistic was not retroactively promoted to a "momentum discovery".
* **The null was tested, not just the alternative.** Three distinct, pre-specified mechanisms
  from the research question (stock vol, liquidity instability, market vol regime) were each
  given a direct, causally implementable test. All failed. A negative result obtained by
  testing the actual mechanisms — rather than by failing to test them — is informative:
  in this panel and period, reversal profitability is not regime-conditional in any way we
  could measure.
* **Power is adequate for the effect sizes at issue.** With ~470 daily observations, effects
  of the magnitude that traders care about (IC ≥ 0.02–0.03) would typically produce t > 2;
  observed t-values (0.1–1.5) indicate the true effects, if any, are small and unstable.
* **Stopping rule prevents false positives.** We stopped after the pre-specified mechanism
  space was exhausted rather than continuing to search specifications, which would inflate the
  expected maximum |t| across trials and manufacture spurious significance.

## Limitations

* **Sample scope.** Two years (2022–2023), one market (CSI500 members), one horizon (5 days).
  Regime-conditional effects can be episodic; a longer panel with more crisis/high-vol episodes
  (e.g., 2015, 2018, 2020) might show conditioning that this window cannot.
* **Regime proxies are crude.** 20d rolling volatility and CV of amount are simple proxies;
  order-book liquidity instability (spreads, depth, Amihud from intraday data) was not
  available in the supplied fields (close/open/volume/amount/tradable/membership only).
* **Metric constraints.** Daily RankIC is invariant to per-day scaling, so day-level regime
  strength can only be expressed by gating, which discards days and reduces power (Trial 4:
  149 days, coverage flagged invalid). A portfolio-backtest metric could test the same idea
  with less information loss.
* **Exploratory only.** All results are exploratory evidence on a single filtered panel; no
  out-of-sample validation, no transaction costs, no performance claims of any kind.
* **Multiple testing.** Four trials were run; even the insignificant rankings among them
  (e.g., H2's −0.021 vs H3's −0.001) should not be over-interpreted.
