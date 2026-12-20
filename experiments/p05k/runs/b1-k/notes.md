# Sealed research notes — overnight gap and subsequent intraday path in dynamic CSI500

## Central question
Does the overnight gap of a CSI500 constituent at the open of session t+1 carry predictive
information for the subsequent five-session return measured from that same open
(open(t+6)/open(t+1)-1), after controlling for the size/industry/beta exposures that the
evaluation protocol prescribes?

## Economic hypothesis (stated before any data is seen)
Overnight gaps are where information arrives while the continuous auction is closed. In a
market with a large retail share and price limits, a positive gap is a noisy, attention-driven
repricing that is only partially incorporated at the open: the first minutes of trading absorb
the rest, and the drift over the following days continues in the direction of the gap
(under-reaction / slow diffusion of overnight information). The competing view is
over-reaction: a gap is a liquidity-driven overshoot that mean-reverts intraday.

Sign chosen: **positive** — larger overnight gap predicts higher forward five-day return from
the t+1 open. This is the under-reaction hypothesis. The over-reaction alternative predicts a
negative relation; if the measured IC is negative the joint proposition is rejected (no sign
flip after the fact).

## Signal formula (main)
For each security i and date t (signal uses only information available at the close of t):
- gap(t) = hfq_open(t) / hfq_close(t-1) - 1   (overnight gap realised at the open of t)
- The signal is the **most recent completed overnight gap**, i.e. gap(t) itself, evaluated
  as-of t, predicting the return from open(t+1) to open(t+6). The one-session lag between the
  signal date and the entry open is deliberate: it removes the same-open execution
  contamination (you cannot trade the open you are measuring) and makes the test a pure
  "does yesterday's gap forecast the next week's open-to-open return" question.
- Cross-sectional standardisation: within each date, the raw gap is winsorised at the 1st/99th
  percentile of the active cross-section, then z-scored (mean 0, population std ddof=0) so the
  signal is dimensionless and comparable across dates. Dates with fewer than 30 valid names or
  zero dispersion are set to NaN (degenerate, not zero).
- Missing gaps (NaN open or close) stay NaN; they are never filled with zero.

## Universe and mask
- Dynamic CSI500: `in_csi500 == 1` AND `tradable == 1` on date t, current active cross-section
  only. The same common mask is applied to the signal, the forward return, and every control
  and variant; no future membership or tradability is used.
- Forward return: hfq_open(t+6)/hfq_open(t+1)-1, requiring both endpoints tradable and in the
  mask; otherwise NaN. No look-ahead in signal construction.

## Windows
- IC sample 2010–2025 (as-of t dates), early 2010–2016, mid 2017–2021, late 2022–2025.
- Backtest 2017–2025, biweekly Top50, TS-CSNet V2, 1x and 2x cost, 0x/1x/2x stress.

## Matched experiment (challenge)
The discriminating falsification control is the **same-day gap reversal of the signal**:
challenge signal = -gap(t) (the over-reaction / mean-reversion variant), on the identical
dates, identical mask, identical forward return and identical standardisation. It is a
matched sign-flip control: if the positive-gap under-reaction story is real, the negated
signal must show negative IC; if the negated signal instead shows positive IC with NW t >= 2,
the direction of the primary is wrong and the joint proposition is rejected by the challenge
gate. The challenge is evaluated with the same `challenge mean_ic > 0 AND nw_t10 >= 2` rule
(extra condition), so a positive challenge IC is evidence *against* the primary sign and
counts as adverse evidence in claims.json.

## Selection policy
No post-result search. Main is the single precommitted formula above. Challenge is the single
precommitted sign-flip control. If the joint rule fails any gate, the verdict is `rejects`
regardless of how many other gates pass. No alternative windows, no alternative signs, no
alternative standardisations are tried after seeing results.

## Exact joint rule (fixed, no unstated gates)
Primary must satisfy ALL of:
1. five-day mean Rank IC >= 0.01;
2. Newey-West t(10) of the daily Rank IC series >= 2;
3. all three period ICs (early, mid, late) strictly positive;
4. partial_ic (size, industry, beta residual) positive with t >= 2;
5. full_ic (size, industry, low_turn60, vol10, ret5 residual) positive with t >= 2;
6. annual excess strictly positive at both 1x and 2x cost;
7. challenge mean_ic > 0 AND challenge nw_t10 >= 2 (the extra condition; a positive challenge
   IC is adverse evidence against the primary sign).
Any failed gate rejects the joint proposition. Statistical non-rejection is not proof of zero;
a missed hurdle is not a claim of population rejection.

## Interpretation commitments
- Prediction, mechanism and tradability are distinct: IC is a cross-sectional rank association,
  not a causal effect; the backtest is a portfolio implementation, not risk-neutralised.
- partial/full residual IC is a linear-removal diagnostic, not portfolio neutralisation and not
  a causal attribution; ex-post beta is not causal.
- Turnover reported by the backtest is actual annual one-way turnover; implied_turnover is a
  proxy. Fees alone never explain negative gross excess.
- All data are historical in-sample; no out-of-sample claim.
