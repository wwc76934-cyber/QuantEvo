# Pre-registration (sealed before any evaluation)

## Central question
Does a cross-sectional "close position in own recent price range" indicator (PRP) in the
dynamic CSI500 jointly pass prediction, incrementality, robustness and tradability gates?

## Economic hypothesis
A close near the top of its own recent (60-trading-day) high-low range signals persistent
buying pressure / information-driven demand (anchoring: investors under-react to gradual
repricing inside a range, so a breakout toward the range top is not yet fully priced).
A close near the bottom signals persistent selling pressure. Hence high PRP should
positively predict next-period returns. Counter-hypothesis: PRP is largely a repackaging
of short-term reversal (recent losers sit near range bottoms and bounce), so any
predictive power may vanish after removing the linear effect of past 5-day return.

## Formula (primary, main role)
For each security on date t, using hfq_close (adjusted close, so splits/dividends do not
create fake range breaks):
- hi60 = rolling max of hfq_close over the trailing 60 trading days including t
- lo60 = rolling min of hfq_close over the trailing 60 trading days including t
- PRP = (close_t - lo60) / (hi60 - lo60), defined only when hi60 > lo60 and the window
  has at least 50 valid (non-missing) closes; otherwise NaN.
Direction: +1 (higher PRP -> higher expected return).

## Universe and mask
Dynamic CSI500: in_csi500 == 1 AND tradable == 1 on date t (current active cross-section
only). Both variants (main and challenge) apply the identical joint finite mask BEFORE any
cross-sectional operation: the cell must be active (in_csi500==1 & tradable==1), PRP must
be finite, and the nuisance ret5 must be finite. ret5 = hfq_close.pct_change(5, fill_method=None)
(5-trading-day close-to-close return ending at t). Missingness: any NaN in the 60-day
window beyond the allowed 10 missing days makes PRP NaN; no forward fill, no back fill.
Matched history: both variants use the same 60-day lookback and the same dates.

## Challenge (one-variable residualization)
On each date, on the common mask, run cross-sectional OLS of PRP on [1, ret5] (intercept
included) and take the residual as the challenge factor. Same dates, same mask, same
primary computation preserved. Challenge gate: mean_ic > 0 AND nw_t10 >= 2.

## Windows / periods
IC sample 2010-2025. Early 2010-2016, mid 2017-2021, late 2022-2025. Backtest 2017-2025,
biweekly Top50, TS-CSNet V2, 1x and 2x cost, stress 0x/1x/2x.

## Controls
partial_ic: size, industry, beta. full_ic: size, industry, low_turn60, vol10, ret5 (no beta).
Neither is portfolio risk neutralization.

## Selection policy
Precommitted target: main role only (PRP, direction +1). Challenge is a diagnostic, not a
candidate. No post hoc sign changes, no alternate windows, no alternate picks. If the joint
rule fails, the proposition is rejected.

## Exact joint rule (fixed)
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period IC positive,
partial_ic and full_ic both positive with respective t >= 2, annual excess at both 1x and
2x strictly positive, AND challenge mean_ic positive AND challenge nw_t10 >= 2.
Any failed gate rejects the joint proposition.

## Falsification conditions
- PRP has no positive Rank IC or insignificant NW t.
- PRP's IC is not positive in all three periods.
- PRP loses significance after size/industry/beta or after size/industry/turnover/vol/ret5.
- PRP residualized on ret5 has non-positive mean IC or NW t < 2 (i.e., PRP is just reversal).
- Annual excess is non-positive at 1x or 2x cost.
