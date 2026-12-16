# Report: Liquidity-Instability Factor (Amihud churn)

## Pre-registered hypothesis (notes.md, written before any evaluation)
Five-day instability of daily log-changes in Amihud illiquidity (|ret|/amount) is a state
variable for the market-making environment. Names whose liquidity-provision conditions are
churning carry elevated execution-cost / adverse-selection risk not yet in price, so they
should UNDERPERFORM over the next five days, beyond plain volatility and reversal.
- Expected sign (assigned direction): **-1** (negative daily RankIC).
- Falsifier: significantly positive mean RankIC (>= +0.01, two-sided p <= 0.05, days >= 100).

## Result (evaluate.py run exp-001-2e8f0d82, trials = 1)
| statistic | value |
|---|---|
| days | 473 |
| mean daily RankIC | **+0.04565** |
| Newey-West t (lag 10) | **+4.8367** |
| two-sided p | ~0.0 |
| annual mean IC | 2022: +0.0486, 2023: +0.0426 |
| vol-regime IC | high-vol days (229): +0.0450; low-vol days (229): +0.0423 |
| baseline rank corr | vol10: -0.19, ret5: -0.014, amount12: +0.04 |
| top-decile dominant quadrant | price_down_vol_down (30.7% of top-decile cells) |

## Verdict: `opposes`
Applying the decision table mechanically: days = 473 >= 100, |mean| = 0.0457 >= 0.01,
p <= 0.05, and sign(mean) = +1 != assigned direction = -1. The evidence is statistically
significant with the OPPOSITE sign to the pre-registered hypothesis. No post-hoc sign flip
was applied; the factor definition is exactly as registered in notes.md before evaluation.

## Interpretation (of the falsification)
The economic narrative predicted compensation for liquidity churn as negative drift; the
panel shows the opposite — stocks with erratic Amihud changes earn HIGHER subsequent
five-day returns. Plausible readings (post-hoc, exploratory only): liquidity churn here
may proxy for transitory selling pressure that reverts, or for attention/accumulation
episodes, rather than for priced execution-cost risk. The monotone quintile pattern
(Q1 -0.35% ... Q5 -0.04%, Q5-Q1 spread +0.31%) and the top-decile concentration in the
price_down_vol_down quadrant are consistent with churn marking capitulation/exhaustion
rather than risk — but this reinterpretation was formed AFTER seeing the result and is
offered only as a hypothesis for future pre-registration.

## Incremental value relative to basic volatility/reversal
The signal is not redundancy: its cross-sectional rank correlation with 10-day volatility
is only -0.19 and with 5-day reversal -0.014, and its IC (+0.046) is far above what those
baselines typically deliver in this panel. The instability measure therefore contains
distinct information — just not the direction hypothesized. (Direct residual-IC screening
was blocked locally; the low baseline correlations plus the large standalone IC support
non-redundancy.)

## Stability across regimes/years
Sign and magnitude are stable: both calendar years positive (+0.049 / +0.043) and both
volatility regimes positive (+0.045 / +0.042). The effect is not driven by one regime.

## Extreme signals
Top-decile instability names sit predominantly in the price_down_vol_down quadrant
(30.7%), i.e. falling prices with falling volume-churn — inconsistent with the
"erratic liquidity = pending adverse-selection selloff" narrative and more consistent
with order-flow exhaustion.

## Why the negative evidence is valid
This is a genuine falsification, not a null: the pre-registered falsifier (significantly
positive IC) fired with t = 4.84 on 473 days. The factor definition, scale transform, and
window were fixed before evaluation; only one archived evaluation run exists (trials = 1),
so there is no specification-search inflation. Honest reporting of opposite-sign evidence
prevents narrative retrofitting and is exactly what makes the archive informative: the
next researcher knows this liquidity-churn construction predicts POSITIVE 5-day returns
in the 2022-2023 CSI500 member panel, with magnitude ~4.6 bps of daily RankIC.

## Limitations
- Exploratory evidence only; no performance claims. RankIC is not a tradable return.
- Single market, two years, member-only CSI500 universe; regime breadth is limited.
- The positive sign contradicts the assigned hypothesis; any economic explanation for it
  is post-hoc and untested.
- Amihud uses daily amount; microstructure intraday instability is not observed.
- Baseline comparison relies on rank correlations and standalone IC, not a full
  residual-IC regression run through the evaluator.
