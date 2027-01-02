# Sealed pre-registration — Directional Efficiency of the 5-day Close Path (CSI500)

## Economic hypothesis (conjecture, not a claim of causality)
A stock's last five closing prices trace a path. If the net displacement over the window is large
relative to the total distance travelled along the way, the move is "efficient": information has been
absorbed in one direction with little back-and-forth. If the net displacement is small relative to the
path length, the price has churned without net progress — noise trading, liquidity provision, or
unresolved disagreement. Conjecture: efficient directional moves are more likely to continue
(under-reaction / slow diffusion of information), while churning paths are more likely to revert.
Hence the signed efficiency ratio should be POSITIVELY related to the next-week return.

## Sign and formula (primary, main)
Let C_t be adjusted close (hfq_close). For each stock and date t:
  net_t   = C_t - C_{t-5}
  path_t  = sum_{k=0..4} |C_{t-k} - C_{t-k-1}|      (five absolute daily close changes)
  ER_t    = net_t / path_t        (in [-1, 1]; undefined if path_t == 0)
  primary = ER_t                  (signed: positive = efficient up-move, negative = efficient down-move)
Direction: long high ER, short low ER (positive sign). No sign flip after seeing evidence.

## Universe, windows, mask
- Universe: dynamic CSI500, rows with in_csi500 == 1 AND tradable == 1 on date t (current active cross section only).
- Signal window: 5 trading sessions of closes (t-5 .. t). No other lookback.
- Minimum observations per cross section: at least 100 valid names on a date, else the date is dropped.
- Missingness: any NaN in the 6 closes needed for the path, or in ret5, or in the nuisance
  (size = log float_mv, industry_id, low_turn60, vol10, ret5) on date t makes the cell invalid.
- Common mask: BOTH main and challenge apply the identical joint finite mask (including nuisance
  availability even in main) before any cross-sectional operation. Same dates, same cells.
- ret5 = hfq_close / hfq_close.shift(5) - 1 (pct_change(fill_method=None) semantics).
- low_turn60 = -rolling mean of turn over 60 sessions (min 60); vol10 = rolling std of daily log
  returns over 10 sessions (min 10); size = log(float_mv); industry = industry_id dummies.
- All computations causal, vectorized pandas/numpy, no rolling apply.

## Challenge (one-variable residualization only)
Same primary ER computed identically on the common mask, then cross-sectional OLS with intercept
of ER on ret5 alone (one variable), per date, on the common mask. Challenge returns residuals only.
No other nuisance is removed in the challenge.

## Matched experiment
main: signed primary ER. challenge: ER residualized on ret5. Identical dates, mask, forward target.
Target: adjusted open t+6 / adjusted open t+1 - 1 on tradable endpoints. IC = cross-sectional
Spearman rank correlation per date; NW t(10) on daily IC; periods early 2010-16, mid 2017-21,
late 2022-25; partial = residualize signal on size, industry, beta; full = residualize on size,
industry, low_turn60, vol10, ret5 (no beta). BT: TS-CSNet V2 2017-25 biweekly Top50, 1x and 2x cost.

## Selection policy
Precommitted: main is the primary. Challenge is a diagnostic only. No post hoc sign changes,
no alternate windows, no alternate picks. If main fails any gate the joint proposition is rejected.

## Exact joint rule (all must hold)
1. Primary five-day mean Rank IC >= 0.01.
2. NW t(10) of daily IC >= 2.
3. All three period IC point estimates positive.
4. partial_ic positive with t >= 2.
5. full_ic positive with t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost.
7. Challenge: mean_ic positive AND nw_t10 >= 2.
Any failed gate rejects the JOINT proposition. A missed hurdle is not a statistical rejection of a
population null. Data-quality checks (coverage, prefix) are separate from these seven economic gates.
