{
 "fields": [
  "volume",
  "hfq_close"
 ],
 "history": "current",
 "lookback": 21,
 "min_names": 40,
 "target": "open(t+6)/open(t+1)-1",
 "hypothesis": "In the dynamic CSI500, the co-movement between daily trading-volume change and price change (a signed volume-price synchronization measure) reflects informed trading that is not yet fully impounded in prices, so stocks whose volume moves in the same direction as their price (positive synchronization) should earn higher returns over the next five tradable sessions; the competing explanation is that this synchronization is a liquidity/attention proxy already spanned by size, industry, beta, turnover, volatility and short-term reversal, or is a mechanical artifact of volume reacting to price.",
 "signal": "sync = corr( dlog(volume), r_close ) over the trailing 20 sessions ending at t, where dlog(volume) = log(volume_s) - log(volume_{s-1}) and r_close = log(hfq_close_s) - log(hfq_close_{s-1}); Pearson correlation with ddof=1 over the 20 paired observations s = t-19..t; signal = sync (higher = volume change moves with price change).",
 "timing": "Signal uses only data up to and including t (rows t-20..t for the 20 log-differences of volume and hfq_close). Entry at open(t+1), exit at open(t+6); label is open(t+6)/open(t+1)-1. Minimum 20 paired observations of both volume and hfq_close differences per stock.",
 "sample": "Universe is the dynamic CSI500: in_csi500 == 1 and tradable == 1 at t only (history=current). Common cross section requires finite signal and finite challenge on the same day; days with fewer than min_names=40 names are masked to NaN for both outputs.",
 "missing": "Complete-case: a stock enters the cross section only if volume and hfq_close are finite and positive on all rows t-20..t so that all 20 log-differences and the correlation are finite; otherwise NaN. Same mask applied to primary and challenge.",
 "order": "Filter to in_csi500==1 & tradable==1 at t; compute log-differences causally; compute trailing 20-session Pearson correlation per stock; apply joint finite mask and min_names; no cross-sectional transform.",
 "controls": "Evaluator partial: size, industry, beta. Evaluator full: size, industry, low_turn60, vol10, ret5 (no beta). No additional controls.",
 "degenerate": "If any volume or hfq_close in the window is non-finite or non-positive, or the 20 paired differences have zero variance in either series, the correlation is undefined and set to NaN; no filling.",
 "challenge": "challenge = corr( dlog(volume), r_close ) over the trailing 20 sessions MINUS corr( dlog(volume), r_close ) over the trailing 5 sessions (s = t-4..t), i.e. the long-window synchronization net of the most recent short-window synchronization. Rationale: if the signal is a persistent informed-trading synchronization it should survive removing the recent 5-day component; if it is merely short-term volume-price reaction/attention it should not. Challenge is tested for retained positive signal (mean_ic > 0 and NW t(10) >= 2).",
 "decision": "Fixed joint rule: primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2; all three period ICs (2010-16, 2017-21, 2022-25) positive; partial_ic (size, industry, beta) positive with t >= 2; full_ic (size, industry, low_turn60, vol10, ret5, no beta) positive with t >= 2; annual excess at 1x and 2x strictly positive; challenge mean_ic positive AND NW t(10) >= 2. Any failed gate rejects the joint proposition. Selection: main is always chosen; no post hoc sign changes. Failure of a gate is not evidence of zero; period differences are not tested for significance."
}