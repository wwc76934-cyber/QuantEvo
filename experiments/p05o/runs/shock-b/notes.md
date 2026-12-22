{
  "fields": [
    "turn"
  ],
  "history": "current",
  "lookback": 60,
  "min_names": 40,
  "target": "open(t+6)/open(t+1)-1",
  "hypothesis": "A sudden jump in turnover (turn(t) far above its own recent average) reflects an attention/information shock whose price pressure is not yet fully absorbed; if it is genuine repricing, high-turnover-jump stocks should keep outperforming over the next five tradable days (positive Rank IC). Rival: the jump is liquidity-provision demand or a transient speculative spike that reverses (negative IC), or it is merely a proxy for size/liquidity/volatility/recent momentum.",
  "signal": "main = zscore_cs( turn(t) / mean(turn, t-59..t) - 1 ), mean = rolling(60, min_periods=60) of turn ending at t; cross-sectional demean and divide by cross-sectional std (ddof=0) each date; NaN if any input missing or mean zero.",
  "challenge": "challenge = zscore_cs( - ( turn(t) - turn(t-1) ) / mean(turn, t-59..t) ), the negative one-day turnover change scaled by the 60-day mean, same cross-sectional zscore; tests whether the main signal is only short-horizon overreaction.",
  "timing": "Signal uses data up to and including close of day t (60-row window t-59..t, plus t-1 for challenge). Target is open(t+6)/open(t+1)-1: enter at open of t+1, exit at open of t+6, five tradable days. No data after t used in signal.",
  "sample": "Dynamic CSI500 membership, current active at t (in_csi500 and tradable at t), 2010-2025 for IC; subperiods 2010-2016, 2017-2021, 2022-2025. Minimum 40 names per date after joint finite mask.",
  "missing": "Any missing turn in the required 60-row window (and t-1 for challenge) yields NaN signal; no filling; zero rolling mean turn yields NaN; evaluator applies joint finite mask on both outputs.",
  "order": "Cross-sectional Spearman Rank IC between signal and forward target each date; mean daily Rank IC; Newey-West t with lag 10. Partial IC: cross-sectional regression of signal on intercept, log float_mv, industry dummies, beta (60-day rolling slope of daily hfq_close returns on equal-weight market return, ddof=1, min 60), residual Rank IC. Full IC: same controls log float_mv, industry dummies, low_turn60 (mean turn t-59..t), vol10 (std of daily hfq_close pct_change t-9..t, ddof=1), ret5 (hfq_close(t)/hfq_close(t-5)-1), WITHOUT beta. No portfolio neutralization.",
  "controls": "size = log(float_mv(t)); industry = industry_id(t) dummies; beta = rolling 60-day OLS slope of stock daily returns on equal-weight cross-sectional mean return, ddof=1, min 60; low_turn60 = rolling mean turn 60; vol10 = rolling std of daily returns 10, ddof=1; ret5 = 5-day close return.",
  "degenerate": "Dates with fewer than 40 finite names dropped; zero cross-sectional std yields NaN signal for that date; zero rolling mean turn yields NaN; regression with collinear controls uses least squares with pinv; no look-ahead.",
  "decision": "ALL required: main mean daily Rank IC >= 0.01; NW t(10) >= 2; all three period ICs positive; partial IC positive with t >= 2; full IC positive with t >= 2; main portfolio annual excess positive at both 1x and 2x costs; challenge mean IC positive with t >= 2. Else reject joint screen. Main selected ex ante as the persistence-of-turnover-jump signal; challenge is the discriminating reversal test."
}