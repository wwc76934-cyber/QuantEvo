# Sealed research notes (written before any evaluation; not edited afterwards)

## Question
In the dynamic CSI 500, does the recent change of intraday amplitude relative to its own
history carry tradable five-day cross-sectional predictive power?

## Economic hypothesis and sign
Intraday amplitude (high-low range scaled by previous close) is a noisy proxy for
information flow, disagreement and liquidity provision costs. A *rise* in amplitude
relative to the stock's own recent norm (amplitude expansion) is hypothesised to signal
elevated disagreement / inventory risk that is not yet fully priced, so that stocks with
larger amplitude expansion subsequently earn HIGHER returns over the next five sessions
(positive sign). The competing view is that amplitude expansion is a lottery/attention
proxy with subsequent underperformance (negative sign). We precommit to the POSITIVE sign:
signal = amplitude expansion, higher value = expected higher forward return.

## Formula (main)
- range_t = (hfq_high_t - hfq_low_t) / hfq_close_{t-1}   (previous close denominator; NaN if
  previous close missing or <= 0; range clipped to >= 0).
- short window S = 5 sessions: A_short = mean(range over t-4..t), min 5 valid obs.
- long window L = 60 sessions: A_long = mean(range over t-59..t), min 40 valid obs.
- signal_t = A_short / A_long - 1   (relative expansion; NaN if A_long <= 0 or missing).
All inputs are observed at or before t (as-of t). No accounting fields used.

## Universe and mask
Dynamic CSI 500: in_csi500 == 1 AND tradable == 1 at date t, current active cross section
only. Same common mask for main, challenge, partial and full controls. Missing signal
values are preserved as NaN (never zero-filled) and excluded from ranking/regression.

## Evaluation
IC target: hfq_open(t+6)/hfq_open(t+1)-1 on tradable endpoints; daily cross-sectional
Spearman rank IC of signal vs target; NW t(10). Periods: 2010-16, 2017-21, 2022-25.
Controls: partial = size (log float_mv) + industry_id dummies; full = size + industry +
low_turn60 + vol10 + ret5 (no beta). Residual IC from cross-sectional OLS of the signal on
the controls with intercept, then rank IC of residual vs forward return.

## Matched challenge (falsification / discriminating control)
The amplitude-expansion signal could simply be a repackaging of the well-known short-term
reversal / turnover / volatility exposures. Challenge = the main signal cross-sectionally
demeaned within date and orthogonalised (cross-sectional OLS with intercept) to the
contemporaneous 5-day past return ret5 and the 60-day turnover level (low_turn60) and
vol10, i.e. the residual of signal on (ret5, low_turn60, vol10) within the same date and
the same mask. If the expansion signal retains positive Rank IC (mean IC > 0 and NW t >= 2)
after removing these exposures, it is not merely a relabelling of reversal/turnover/vol;
if it vanishes, the apparent predictive power is attributable to those confounds. This
discriminates "amplitude expansion per se" from "amplitude expansion as a proxy for
turnover/volatility/reversal". Same dates, same mask, same missingness as main.

## Selection policy and joint rule
Roles: main (primary formula), challenge (matched residual variant). Select main.
Joint proposition accepted only if ALL hold: primary 5-day mean Rank IC >= 0.01 AND NW
t(10) >= 2; all three period ICs positive; partial_ic and full_ic positive with respective
t >= 2; annual excess strictly positive at both 1x and 2x cost; challenge mean_ic > 0 AND
NW t(10) >= 2. Any failure rejects the joint proposition. No post hoc sign changes or
alternate picks. All data historical in-sample.
