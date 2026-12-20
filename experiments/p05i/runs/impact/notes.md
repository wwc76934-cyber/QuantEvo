# Pre-registration (sealed, written before any data access)

## Central question
In the dynamic CSI 500 universe, does the price change per unit of traded amount (an inverse
"price impact per yuan" / Amihud-style illiquidity proxy) form a cross-sectional signal that
jointly satisfies prediction, incrementality, robustness and tradability conditions?

## Economic hypothesis (conjecture, not a causal claim)
A large absolute price move on little traded amount indicates that the stock is thin / has
high price impact: the marginal investor demands a premium for bearing illiquidity, and the
price move is more likely to be information-driven than liquidity-driven. Hence the
signed five-day return divided by the five-day average traded amount should be positively
related to subsequent returns (illiquid, strongly-moving names earn higher expected returns).
Direction: POSITIVE (higher factor -> higher future return). Sign is fixed here and never
changed after seeing evidence.

## Formula (primary, "main")
For each date t and security i, using only data up to and including t:
  r5(t)   = hfq_close(t) / hfq_close(t-5) - 1        (5-session return, pct_change(5, fill_method=None))
  amt5(t) = mean over the last 5 sessions (t-4..t) of amount  (rolling(5).mean())
  raw(t)  = r5(t) / amt5(t)                           (price change per unit of traded amount)
  factor(t) = cross-sectional z-score of raw(t) on the active mask at date t
              (subtract cross-sectional mean, divide by cross-sectional std, ddof=0)
Higher factor = larger price move per yuan traded. No winsorisation, no sign flip.

## Universe and mask
Active cross section at date t: in_csi500 == 1 AND tradable == 1 (both, same date).
Common finite mask applied identically to main and challenge BEFORE any cross-sectional
operation: active AND hfq_close(t), hfq_close(t-5) finite AND amount finite on all of
t-4..t AND ret5(t) finite (ret5 = hfq_close(t)/hfq_close(t-5)-1, the nuisance).
Minimum observations: at least 30 active names with finite raw at date t; dates with fewer
are dropped (factor row left NaN). No forward fill, no back fill, no cross-date imputation.

## Nuisance and challenge variant
Nuisance = ret5(t) (past five-day close-to-close return), same date, same mask.
Challenge: on the identical common finite mask, per date, OLS of the primary factor on
[1, ret5] across securities (np.linalg.lstsq, intercept included), return residuals.
Main returns the original signed primary factor only (ret5 used only for masking, its
linear effect is NOT removed). Both variants share the identical mask, dates and history.

## Windows and evaluation
IC = daily cross-sectional Spearman rank correlation between factor(t) and the forward
target; target = hfq_open(t+6)/hfq_open(t+1) - 1 on tradable endpoints (as specified).
IC sample 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
Primary statistic: five-day mean of daily Rank IC, Newey-West t with 10 lags.
Controls (cross-sectional rank correlation of factor with): size (log float_mv),
industry (industry_id), low_turn60 (negative 60-day mean turnover), vol10 (10-day std of
daily log returns, min 10), ret5. Partial IC = size+industry+beta; full IC = size+industry+
low_turn60+vol10+ret5 (no beta). Beta is ex-post, not causal attribution.

## Matched experiment
main vs challenge differ only by the one-variable cross-sectional OLS residualisation on
ret5; same dates, same mask, same target, same evaluation code.

## Selection policy
Only two pre-registered roles: main, then challenge. Always select main. No alternative
windows, signs, formulas or universes are tried; no post hoc sign change.

## Joint rule (fixed, all must hold)
1. Prediction: primary five-day mean Rank IC >= 0.01 AND Newey-West t(10) >= 2.
2. Robustness: all three period ICs positive.
3. Incrementality: partial_ic positive with t >= 2 AND full_ic positive with t >= 2.
4. Tradability: annual excess strictly positive at both 1x and 2x cost.
5. Extra task condition: challenge mean_ic positive AND challenge NW t(10) >= 2.
6. Economic: the sign must match the pre-registered positive direction.
7. Joint: any single failed gate rejects the joint proposition; a missed hurdle is not a
   statistical rejection of a population null.

## Seven economic decision criteria (separate from data-quality checks)
E1 Prediction (IC level and NW t).
E2 Robustness across early/mid/late periods.
E3 Incrementality vs size, industry, beta (partial IC).
E4 Incrementality vs size, industry, low_turn60, vol10, ret5 (full IC).
E5 Tradability: positive annual excess at 1x and 2x.
E6 Robustness to the ret5 nuisance (challenge IC and t).
E7 Economic sign consistency with the pre-registered positive direction.
Data-quality checks (not economic criteria): coverage of active names per date and the
prefix/availability of the common mask; these are reported, not gated.
