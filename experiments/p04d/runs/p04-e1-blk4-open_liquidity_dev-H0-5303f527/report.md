# Report — Liquidity Instability (LI) factor

## Hypothesis (pre-registered in notes.md before any evaluation)
Instruments whose traded value churns irregularly day-to-day have *unstable
liquidity*: the marginal liquidity provider is unreliable (flow-driven, possibly
informed or stressed traders), so rational investors demand a premium and such
names underperform. **Expected sign: −1** (higher LI ⇒ lower 5-day returns).
**Falsifier:** significantly positive mean RankIC, or |mean| < 0.01 / p > 0.05.
No post-hoc sign flips were made; both trials were evaluated against −1.

## Construction
LI_t,i = std_20( Δlog(amount)_t,i ), Δlog(amount) = log(amount_t) − log(amount_{t−1}),
window 20 days, min_periods 10, NaN where amount is missing/non-positive (no
imputation). Scale-free by construction (a growth-rate volatility).

## Results

| Trial | Factor | Days | Mean RankIC | NW t (10) | p | 2022 IC | 2023 IC |
|---|---|---|---|---|---|---|---|
| 1 (exp-001) | LI (primary) | 468 | **−0.02144** | −2.99 | 0.0028 | −0.0315 | −0.0115 |
| 2 (exp-002) | LI ⊥ reversal + volatility | 468 | −0.00227 | −0.26 | 0.79 | −0.0152 | +0.0104 |

**Primary hypothesis: SUPPORTS the assigned direction.** All pre-set evidence
thresholds met: 468 ≥ 100 days, |mean| = 0.0214 ≥ 0.01, two-sided p = 0.0028 ≤ 0.05,
sign negative as assigned.

**Stability.** Same sign in both years (2022 −0.0315, 2023 −0.0115) and in both
volatility regimes (high-vol days −0.029, low-vol days −0.0131; 229 days each).
The signal is roughly twice as strong in high-volatility regimes — consistent
with the liquidity-premium narrative being most binding when liquidity is scarce.

**Incremental value: valid negative.** LI has rank correlation 0.34 with 10-day
volatility and 0.09 with 5-day reversal. After daily cross-sectional
orthogonalization on those two basics (residual corr with vol10 ≈ 0.05), the mean
IC collapses to −0.0023 (p = 0.79) with a year sign flip (2023 +0.0104). By the
pre-registered falsifier this is *no directional evidence* of incrementality:
in this sample LI is largely a repackaged low-volatility effect.

**Extremes vs narrative.** Top-LI-decile days split ~34% price-up/amount-up and
~31% price-down/amount-down (dominant quadrant: price_up_vol_up) — i.e. extreme
LI names are churning with elevated activity on price moves, matching the
attention/positioning-churn story. But mean 5-day returns by LI quintile are only
weakly monotone (Q1 −0.00115 … Q4 −0.00227, Q5 −0.00132; Q5−Q1 spread −0.00017):
the extreme quintile is directionally consistent yet softer than Q4, so the
tail narrative is only weakly supported by realized returns.

## Why the negative incremental result is valid evidence
The residual test was specified, with its own falsifier, in notes.md *before* it
was run; its direction was fixed at −1 and never flipped. A pre-registered null
is informative: it localizes the finding — LI predicts returns only through what
it shares with return volatility, not through liquidity-specific churn. Reporting
it honestly prevents overstating a factor whose marginal content is negligible.
Valid negative results are valuable precisely because they were falsifiable and
survived falsification in the direction opposite to the hypothesis.

## Limitations
- Single market (CSI500 members), 2022–2023 only; regime breadth is limited to
  two years and a binary vol split.
- Rank IC of −0.02 is small in absolute terms; economic value after costs is
  untested (exploratory only, no performance claims).
- Overlapping 5-day horizons inflate significance; NW lag 10 mitigates but does
  not eliminate this.
- Only two pre-specified trials; no specification search was run, but the primary
  window (20d) and min_periods were chosen a priori without tuning.
- Residualization uses OLS on levels; a rank-based orthogonalization might differ.
