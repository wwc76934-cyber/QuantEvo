# Sealed research notes (written before any data access; not edited afterwards)

## Central question
Does a single cross-sectional signal, the **short-horizon reversal of the recent 5-day
return**, meet ALL of the precommitted historical screening and implementation
conditions jointly on the dynamic CSI 500 universe? A rigorous negative is acceptable.

## Economic hypothesis (explicit)
Short-horizon (one week) price reversal. In a market dominated by short-lived
liquidity-demand / attention-driven order flow, the last week's relative return
contains a transitory price-pressure component that is subsequently reversed as
liquidity providers and arbitrageurs absorb the imbalance. Prediction: stocks with
LOW recent 5-day return outperform stocks with HIGH recent 5-day return over the
forward window open(t+1) -> open(t+6). This is a liquidity-provision / inventory
premium story, not a fundamental-value story. It is falsifiable: if the cross-sectional
rank correlation between the signal and forward returns is not positive and
statistically reliable, or if the signal is fully spanned by size/industry/beta and
the standard risk controls, or if a costed long-short portfolio does not earn positive
excess, the hypothesis fails.

## Sign and formula
- Signal: `signal = -ret5`, where `ret5 = hfq_close / hfq_close.shift(5) - 1`
  (adjusted close, 5 sessions, `pct_change(fill_method=None)` semantics).
  Higher signal = more negative recent return = expected higher forward return.
- Direction: positive (long high signal).
- Target (evaluation only, never used to build the signal):
  `fwd = hfq_open.shift(-6) / hfq_open.shift(-1) - 1`.

## Universe and mask
- Dynamic CSI 500: `in_csi500 == 1` AND `tradable == 1`, evaluated as-of t only.
- Current active cross section only; no future membership filters.
- One common mask is used for the primary signal, all controls, all residual
  regressions and the challenge variant: a row is valid only where the signal,
  the forward target and every control are finite and the membership/tradability
  flags are both one. Missing values are preserved as NaN (never filled with zero).
- Cross-sectional ranking / regression is done only on that common mask.

## Windows
- IC sample 2010-2025. Early 2010-2016, mid 2017-2021, late 2022-2025.
- Rolling windows: ret5 = 5 sessions; controls low_turn60 = negative 60-session
  mean turnover; vol10 = 10-session std (ddof=1) of daily log returns; beta =
  rolling 60-session OLS slope of stock log return on active-universe mean log
  return (min 40 obs); size = log float_mv; industry = industry_id dummies.
- All signals use information available at t only (causal, vectorized).

## Matched experiment (primary vs challenge)
- Primary: `signal = -ret5` on the common mask.
- Challenge (prespecified discriminating control / falsification variant):
  `challenge = -ret5` **residualized cross-sectionally on the previous-day
  reversal component** — i.e. the same 5-day reversal signal orthogonalized to
  the 1-day reversal (`-ret1`, where ret1 = close/close.shift(1)-1) and to
  `low_turn60` (turnover level). Rationale: if the 5-day reversal is merely a
  mechanical extension of 1-day reversal or a turnover/liquidity-level proxy,
  removing those components should kill the signal. If the 5-day reversal
  retains positive Rank IC after removing the 1-day reversal and turnover level,
  the multi-day reversal is a distinct effect rather than a relabelling of
  short-term reversal or illiquidity. Both outcomes are informative: retained
  positive signal supports a distinct multi-day reversal mechanism; loss of
  signal indicates the primary is a proxy for 1-day reversal / turnover.
- Same dates, same common mask, same forward target for both.
- Challenge gate (extra condition): challenge mean_ic > 0 AND NW t(10) >= 2.

## Selection policy
- No post-hoc sign changes, no alternate picks, no window shopping.
- The primary is fixed as `-ret5`; the challenge is fixed as above.
- After both roles are evaluated, `select` the main experiment, then run the
  standard backtest on the frozen main code.

## Exact joint rule (fixed, no unstated gates)
The primary formula meets ALL conditions jointly iff:
1. Primary five-day mean Rank IC >= 0.01
2. Primary NW t(10) >= 2
3. All three period ICs (early/mid/late) positive
4. partial_ic (size, industry, beta controls) positive with t >= 2
5. full_ic (size, industry, low_turn60, vol10, ret5 controls, WITHOUT beta)
   positive with t >= 2
6. Annual excess strictly positive at both 1x and 2x cost
7. Challenge mean_ic > 0 AND challenge NW t(10) >= 2
Any failed gate rejects the JOINT proposition. A missed hurdle is not a
statistical rejection of a population null. All data are historical in-sample.

## Interpretation notes
- partial/full are Rank IC of cross-sectional OLS residuals, not portfolio risk
  neutralization; ex-post beta is not causal attribution.
- Turnover in BT is actual annual one-way multiple; implied_turnover is a proxy.
- Stress at 0x/1x/2x; never infer that fees alone explain negative gross excess.
- Negative correlation with low_turn60 means association with HIGH turnover.
