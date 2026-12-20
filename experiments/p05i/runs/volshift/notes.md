# Pre-registration (sealed)

## Economic hypothesis
In the dynamic CSI 500, a stock whose recent (5-session) daily-return volatility has risen relative to its own longer (60-session) baseline is in a state of newly elevated uncertainty / attention. Conjecture: short-horizon (t+1 open to t+6 open) returns are, on the cross-section, higher for stocks with a *positive* change in volatility (recent vol above its longer-window baseline), because rising volatility proxies for information arrival / repricing pressure that is not yet fully reflected in prices. The sign is therefore POSITIVE: signal = log(vol5 / vol60) with vol5 = std of daily log returns over last 5 sessions, vol60 = std over last 60 sessions. (Alternative story: high recent vol = lottery demand / overpricing, which would predict a negative sign; we pre-commit to positive and treat a negative result as rejection.)

## Formula
- r_t = log(close_t / close_{t-1}) (adjusted close hfq_close).
- vol5 = rolling std (ddof=1) of r over 5 sessions, min_periods=5.
- vol60 = rolling std (ddof=1) of r over 60 sessions, min_periods=60.
- raw = log(vol5) - log(vol60); signal = raw (no winsorising, no cross-sectional standardisation needed for rank IC; for OLS residualisation raw is used).
- Direction: positive (higher signal -> higher expected return).

## Universe and mask
- Active cross-section: in_csi500 == 1 AND tradable == 1 on date t.
- Common finite mask applied identically to main and challenge before any cross-sectional operation: active, vol5 finite, vol60 finite, ret5 finite, and nuisance fields finite (float_mv, industry_id, beta proxy, low_turn60, vol10, ret5). Minimum observations per date: 30 securities; dates with fewer are dropped.
- History: 60 sessions of returns required (so first valid date ~ 2010-04). Missingness: any NaN in required fields -> excluded for that date in both variants.

## Nuisance / controls
- ret5 = hfq_close / hfq_close.shift(5) - 1.
- low_turn60 = -rolling mean of turn over 60 sessions (min 60).
- vol10 = rolling std of daily log returns over 10 sessions (min 10).
- beta proxy: 60-day rolling covariance of stock log return with equal-weight active-universe mean log return divided by variance of market return (min 60).
- size = log(float_mv); industry = industry_id dummies.
- partial_ic: cross-sectional OLS of forward return on signal + size + industry + beta; t-stat of signal coefficient.
- full_ic: cross-sectional OLS of forward return on signal + size + industry + low_turn60 + vol10 + ret5 (no beta); t-stat of signal coefficient.

## Challenge (one-variable residualisation)
- Challenge = cross-sectional OLS residual of the primary signal on ret5 with intercept, on the identical common mask and dates. Same dates, same mask, same forward return. Challenge mean Rank IC must be positive AND NW t(10) >= 2.

## Evaluation
- IC target: hfq_open(t+6)/hfq_open(t+1) - 1 on tradable endpoints.
- IC 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- NW t with 10 lags on daily Rank IC series.
- BT: TS-CSNet V2 2017-2025 biweekly Top50, turnover annual one-way, implied_turnover proxy, stress 0x/1x/2x.

## Seven economic decision criteria (separate from data-quality checks)
1. Prediction: primary five-day mean Rank IC >= 0.01.
2. Statistical significance: NW t(10) >= 2.
3. Stability across periods: all three period ICs positive.
4. Incremental value vs size/industry/beta: partial_ic positive with t >= 2.
5. Incremental value vs size/industry/low_turn60/vol10/ret5: full_ic positive with t >= 2.
6. Tradability: annual excess strictly positive at both 1x and 2x cost.
7. Challenge robustness: residualised signal mean IC positive and NW t(10) >= 2.
Data-quality checks (coverage, prefix, minimum observations, missingness) are not economic criteria.

## Joint rule
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period IC positive, partial_ic and full_ic positive with t >= 2 each, annual excess at 1x and 2x strictly positive, AND challenge mean_ic positive AND NW t(10) >= 2. Any failed gate rejects the joint proposition. No post hoc sign changes.

## Selection policy
Evaluate main and challenge; always select main. No alternate picks.
