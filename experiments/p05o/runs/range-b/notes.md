{
  "fields": ["hfq_high", "hfq_low", "hfq_close"],
  "history": "current",
  "lookback": 61,
  "min_names": 40,
  "target": "open(t+6)/open(t+1)-1",
  "hypothesis": "Range-position (proximity of close to the 60-day high-low range) is a short-horizon cross-sectional predictor. Mechanism: underreaction/anchoring to recent extremes and slow diffusion of firm-specific information make stocks near the top of their own trading range continue to outperform over the next week; the rival mechanism is short-term reversal / overextension, under which stocks near the top of the range subsequently underperform. Predicted sign of the main signal is positive.",
  "signal": "main = (d['hfq_close'] - min60(d['hfq_low'])) / (max60(d['hfq_high']) - min60(d['hfq_low'])), where min60/max60 are rolling 60-row windows with min_periods=60 on rows t-59..t, shifted by 1 so only information up to t-1 is used; zero-range cases yield NaN.",
  "challenge": "challenge = -(d['hfq_close'] - d['hfq_low']) / (d['hfq_high'] - d['hfq_low']) using the single most recent completed bar t-1 (one-day intraday close location, shifted by 1). This is a different signed equation: it tests whether the predictive content is genuinely about position in a multi-week trading range rather than a one-day intraday reversal/continuation effect, and it carries the opposite sign to the main signal.",
  "timing": "Signal at date t uses bars up to and including t-1 (shift(1)); target is open(t+6)/open(t+1)-1, i.e. entry at the open of t+1 and exit at the open of t+6, so the signal is strictly pre-trade and no look-ahead is used.",
  "sample": "Dynamic CSI500 constituents active at t (current membership), tradable at t, joint finite mask on both signals, at least min_names=40 names per date; IC 2010-2025, sub-periods 2010-2016, 2017-2021, 2022-2025.",
  "missing": "Missing inputs remain NaN; rolling windows require all 60 observations (min_periods=60); zero-range denominators produce NaN; no filling, no forward fill, no extra validity gates.",
  "order": "Cross-sectional Rank IC (Spearman) per date between signal and forward target; daily IC series aggregated by mean with Newey-West t(10); portfolio sorts on the main signal only.",
  "controls": "Partial residual IC regresses the signal cross-sectionally on size (float_mv), industry_id and beta; full residual IC regresses on size, industry_id, low_turn60, vol10 and ret5 without beta; intercept included, residual Rank IC computed; no portfolio neutralization.",
  "degenerate": "Dates with fewer than min_names valid names, zero cross-sectional variance, or zero range are dropped; both signals share the joint finite mask.",
  "decision": "ALL required: main mean daily Rank IC >= 0.01, NW t(10) >= 2, all three period ICs positive, partial IC positive with t >= 2, full IC positive with t >= 2, main portfolio annual excess positive at both 1x and 2x costs, challenge mean IC positive with t >= 2. Main is selected ex ante as the range-position signal; challenge is the one-day intraday-location control. Else reject the joint screen."
}
