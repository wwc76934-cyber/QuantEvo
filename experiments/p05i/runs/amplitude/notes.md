# Pre-registration (sealed)

## Question
In the dynamic CSI500 universe, does a relative intraday amplitude (high-low range) signal jointly satisfy
positive cross-sectional prediction, incremental information beyond size/industry/beta and beyond
size/industry/low_turn60/vol10/ret5, robustness across sub-periods, and tradability (positive annual
excess at 1x and 2x cost)? A rigorous negative is acceptable.

## Economic hypothesis and sign
Intraday range (high-low)/open measures disagreement/attention and liquidity-provision demand. Stocks
with unusually wide intraday range relative to their own recent range attract speculative, attention-driven
buying and carry a short-horizon overpricing premium that subsequently reverses; equivalently, wide-range
days proxy for transient price pressure. Therefore the signal is expected to be **negatively** related to
future 5-day returns: we define the signal as the negative of the relative amplitude, so the economic
direction is **long low relative amplitude, short high relative amplitude** (positive IC expected).

## Formula
- amp_t = (hfq_high_t - hfq_low_t) / hfq_open_t   (daily relative amplitude, requires open>0, high>=low)
- relamp_t = amp_t / rolling_mean(amp, 20, min_periods=15)   (relative to own recent amplitude)
- signal_t = - relamp_t   (signed primary; higher = narrower-than-usual range = expected higher return)
- All operations causal, vectorized, pct_change(fill_method=None) where returns are used.

## Universe and mask
- Active cross section: in_csi500 == 1 AND tradable == 1 on date t.
- Common joint finite mask applied identically to main and challenge BEFORE any cross-sectional
  operation: active, signal finite, ret5 finite (ret5 = hfq_close/hfq_close.shift(5)-1, adjusted close),
  and nuisance finite. Main does NOT remove ret5's effect; it only masks on its availability.
- Minimum observations: at least 30 active names with finite signal and nuisance per date; dates with
  fewer are dropped. Minimum history: 15 valid amplitude observations in the 20-day window.
- Missingness: no forward fill, no interpolation; NaN propagates and is excluded by the common mask.

## Nuisance (challenge)
One-variable cross-sectional OLS residualization of the primary signal on ret5 with intercept, on the
identical common mask, same dates: signal_resid = signal - (a + b*ret5) fitted per date by OLS.
Challenge returns only the residuals. Main returns the original signed primary.

## Windows and evaluation
- IC sample 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- IC target: adjusted open t+6 / adjusted open t+1 - 1 on tradable endpoints.
- partial_ic controls: size, industry, beta. full_ic controls: size, industry, low_turn60, vol10, ret5
  (no beta). Neither is portfolio risk neutralization.
- BT: TS-CSNet V2 2017-2025 biweekly Top50, turnover annual one-way, stress 0x/1x/2x.

## Matched experiment
main and challenge share identical dates, mask, history and missingness; challenge differs only by the
ret5 residualization. This tests whether the signal depends on short-term reversal.

## Selection policy
Precommitted target is the primary formula above; no post hoc sign changes or alternate picks.
Select main.

## Exact joint rule (fixed)
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period ICs positive, partial_ic and
full_ic both positive with respective t >= 2, annual excess strictly positive at both 1x and 2x, AND
the challenge condition: challenge mean_ic positive AND NW t(10) >= 2. Any failed gate rejects the
joint proposition. Hurdle misses are not claims of statistical rejection of a population null.
