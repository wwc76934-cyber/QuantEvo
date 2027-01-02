{
 "fields": [
  "hfq_open",
  "hfq_close",
  "hfq_high",
  "hfq_low"
 ],
 "history": "continuous",
 "lookback": 21,
 "min_names": 40,
 "target": "open(t+6)/open(t+1)-1",
 "hypothesis": "Recent price moves in CSI500 names may be driven by asymmetric information absorption: large upside moves reflect informed buying that persists, while downside moves are dominated by liquidity provision and mean-revert. If so, a signed asymmetry measure (upside minus downside semi-deviation of daily returns) should positively predict the next five-day cross-sectional return. Rival: both tails are symmetric volatility and the asymmetry carries no incremental information beyond size, industry, beta, turnover, volatility and short-term reversal.",
 "signal": "r = hfq_close/hfq_close.shift(1)-1; up = sqrt(mean(max(r,0)^2)); dn = sqrt(mean(max(-r,0)^2)); rng = (hfq_high.rolling(20).max() - hfq_low.rolling(20).min()) / hfq_close; a = (up - dn) / (rng + 1e-12) over the trailing 20 daily returns ending at t (21 close rows); NaN if any input NaN or rng zero",
 "challenge": "r = hfq_close/hfq_open-1; up = sqrt(mean(max(r,0)^2)); dn = sqrt(mean(max(-r,0)^2)); rng = (hfq_high.rolling(20).max() - hfq_low.rolling(20).min()) / hfq_close; b = (up - dn) / (rng + 1e-12) over the same trailing 20 days; tests whether the asymmetry is an overnight-gap phenomenon rather than intraday information absorption",
 "timing": "Signal at close of t uses hfq_close rows t-20..t and hfq_close at t-21 for the first return; target is open(t+6)/open(t+1)-1, so the position is entered at open t+1 after the signal is known and held five trading days. No information after t is used.",
 "sample": "Dynamic CSI500 constituents active at t (current membership), tradable at t, with finite signal and target; IC windows 2010-2016, 2017-2021, 2022-2025 and full 2010-2025.",
 "missing": "Any NaN in the 21 close rows, 20 high/low rows, or 20 returns makes the signal NaN; missing inputs remain NaN, no filling. Names with non-finite signal or target are dropped by the joint mask; cross-sectional ranks computed only on finite names.",
 "order": "Daily cross-sectional Spearman rank IC between signal at t and forward five-day return; Newey-West t with 10 lags on the daily IC series. Portfolio sorts long top quintile, short bottom quintile, equal weight, rebalanced daily, no neutralization.",
 "controls": "Partial: cross-sectional regression of signal on log float_mv, industry dummies and 60-day beta to equal-weighted market return, then rank IC of residual. Full: additionally low_turn60 (60-day mean turn), vol10 (10-day std of daily returns, ddof=1) and ret5 (5-day return), without beta. Intercept included; residual rank IC.",
 "degenerate": "If denominator is zero or any input missing the signal is NaN; if fewer than 40 finite names on a date the date is excluded; zero-variance cross-sections yield undefined IC and are dropped.",
 "decision": "Main passes only if ALL: mean daily Rank IC >= 0.01; NW t(10) >= 2; IC positive in all three periods; partial IC positive with t >= 2; full IC positive with t >= 2; main long-short annual excess positive at both 1x and 2x costs; challenge mean IC positive with t >= 2. Otherwise reject joint screen. Main is the semi-deviation asymmetry; challenge is the intraday-return version, chosen ex ante as the discriminating test of the overnight-gap rival."
}