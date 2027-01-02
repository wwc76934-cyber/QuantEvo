{
 "fields": [
  "hfq_high",
  "hfq_low",
  "hfq_close"
 ],
 "history": "current",
 "lookback": 21,
 "min_names": 40,
 "target": "open(t+6)/open(t+1)-1",
 "hypothesis": "Range position is a short-horizon reversal signal. A stock's close near the top of its own 20-day high-low range reflects recent buying pressure that has pushed price toward the edge of its recent trading band; liquidity providers and short-term profit takers then absorb that pressure, so the stock underperforms over the next week. Predicted sign of the signal is negative. Rival mechanism: range position is a breakout/trend-continuation signal (52-week-high style anchoring), under which stocks near the top of their range keep outperforming and the sign would be positive.",
 "signal": "main = -((hfq_close - rolling_min(hfq_low,20)) / (rolling_max(hfq_high,20) - rolling_min(hfq_low,20))) where rolling_min and rolling_max are over the 20 rows ending at t inclusive (min_periods=20); if the denominator equals 0 the value is NaN. Signed so that a higher value means a lower range position (closer to the bottom of the range).",
 "challenge": "challenge = +((hfq_close - rolling_min(hfq_low,20)) / (rolling_max(hfq_high,20) - rolling_min(hfq_low,20))) with the same 20-row window ending at t inclusive and the same zero-denominator rule. It is the exact negation of the main signal on the same sample, so it tests whether the range-position relation is reversal (main positive, challenge negative) or continuation (challenge positive, main negative); only one of the two can pass the positive-IC gate.",
 "timing": "Signal uses rows up to and including t: hfq_close(t), hfq_high(t), hfq_low(t) and the 19 prior rows (t-19..t). Target is open(t+6)/open(t+1)-1, i.e. entry at the open of t+1 and exit at the open of t+6, so the signal is strictly before the tradable window. No lag beyond the window itself; the 20-row window requires 20 rows including t, and the registered lookback of 21 rows includes t plus one extra warmup row so the first possible observation is the 21st row.",
 "sample": "Dynamic CSI500 constituents active at t (in_csi500) and tradable at t, 2010-2025 for IC; periods 2010-2016, 2017-2021, 2022-2025. Joint finite mask applied to signal and target; cross-section kept only when at least 40 names are finite.",
 "missing": "Any missing hfq_high, hfq_low or hfq_close in the 20-row window makes the signal NaN; missing target makes the pair dropped; no filling, no forward fill, no extra validity gates. Zero range (max high == min low) gives NaN.",
 "order": "Rows sorted by date ascending, securities as columns; rolling statistics computed along axis=0 time per security; cross-sectional Rank IC computed per date across securities.",
 "controls": "Partial: signal regressed on intercept, size (log float_mv), industry_id dummies and beta (60-day rolling beta vs equal-weight market proxy, ddof=1) then residual Rank IC. Full: signal regressed on intercept, size, industry_id dummies, low_turn60 (mean turn over 60 rows), vol10 (std of daily returns over 10 rows, ddof=1) and ret5 (hfq_close(t)/hfq_close(t-5)-1) WITHOUT beta, then residual Rank IC. No portfolio neutralization.",
 "degenerate": "If fewer than 40 finite names on a date, that date is dropped; if a regression is rank-deficient, the evaluator's residualization handles it; zero-range windows are NaN and never filled.",
 "decision": "Ex ante main is the negative range-position signal. Joint screen passes only if ALL hold: main mean daily Rank IC >= 0.01, NW t(10) >= 2, all three period ICs positive, partial IC positive with t >= 2, full IC positive with t >= 2, main portfolio annual excess positive at both 1x and 2x costs, and challenge mean IC positive with t >= 2. Otherwise reject the joint screen. No post hoc changes."
}