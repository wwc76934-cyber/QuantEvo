# Pre-registration (sealed)

## Economic hypothesis
In the dynamic CSI 500 universe, a stock trading below its own recent highest adjusted close
(deep drawdown from its own 60-session high) reflects unresolved selling pressure /
overhang and investor underreaction to bad news, so it should continue to underperform
over the next week. Conversely, stocks near their own recent high have absorbed supply and
show strength continuation. Hence the signed primary signal is the (negative) drawdown:
`dd60 = hfq_close / rolling_max_60(hfq_close) - 1` (<= 0), and we expect a POSITIVE
cross-sectional rank IC with the forward 5-day return (higher dd60 = closer to high =
better future return). Direction: long high dd60 (near-high), short deep drawdown.

## Formula (primary, main)
- `dd60_t = hfq_close_t / max_{s in [t-59, t]} hfq_close_s - 1`, causal, min_periods = 60.
- Signal = dd60 (float64). No sign flip, no winsorization, no cross-sectional transform
  beyond the evaluator's rank IC.
- Rationale for window: 60 sessions (~one quarter) is long enough to span a typical
  correction and short enough to stay "recent"; it is a standard intermediate horizon
  distinct from the 5-day reversal horizon of ret5.

## Universe, timing, mask
- Dynamic CSI 500: `in_csi500 == 1 AND tradable == 1` at date t (current active cross section).
- Common mask applied identically to main and challenge BEFORE any cross-sectional op:
  active & tradable & finite dd60 & finite ret5 (ret5 = hfq_close/hfq_close.shift(5)-1,
  pct_change(fill_method=None)) & at least 30 names on the date.
- No other control availability filter; evaluator handles size/industry/beta/vol/turn.
- History: 2009-2025 panel; IC evaluation 2010-2025; periods early 2010-16, mid 2017-21,
  late 2022-25. Forward target (adjusted open t+6 / t+1 - 1) handled by evaluator only.
- Missingness: any NaN in dd60 or ret5 drops the cell for both variants; no filling.

## Matched experiment
- main: returns dd60 on the common mask (ret5 effect NOT removed).
- challenge: identical dd60 on the identical mask, then per-date cross-sectional OLS of
  dd60 on [1, ret5] (intercept + ret5), returning residuals only. One nuisance variable.
- Same dates, same names, same mask in both; only the residualization differs.

## Selection policy
- Only two roles: main, challenge. Always select main (precommitted target).
- No alternate windows, no sign changes, no post hoc picks after seeing evidence.

## Fixed joint rule (all must hold; any failure rejects the joint proposition)
1. Primary 5-day mean Rank IC >= 0.01.
2. Primary NW t(10) >= 2.
3. All three period ICs positive (early/mid/late).
4. partial_ic (size, industry, beta) positive with t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) positive with t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost (BT TS-CSNet V2 2017-25
   biweekly Top50).
7. Challenge mean_ic positive AND NW t(10) >= 2 (ret5-only residualization).
- Economic gate: the drawdown mechanism must be economically coherent; statistical
  support without economic sense still rejects.
- No post hoc sign changes; all data historical in-sample.
