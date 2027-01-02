{
 "fields": [
  "hfq_open",
  "hfq_close",
  "hfq_high",
  "hfq_low",
  "volume",
  "amount",
  "turn",
  "float_mv",
  "industry_id"
 ],
 "history": "continuous",
 "lookback": 21,
 "min_names": 40,
 "target": "open(t+6)/open(t+1)-1",
 "hypothesis": "In dynamic CSI500, a rise in traded share count (volume) that is synchronized with a price rise reflects informed accumulation or attention-driven demand, so the co-movement of volume change and price change over the past month should predict positive relative returns over the next five tradable days. Rival: the same co-movement is a liquidity-provision or overreaction pattern (high volume on up days marks distribution or exhaustion), predicting negative relative returns, or it is merely a proxy for size, industry, beta, turnover, volatility or short-term reversal.",
 "signal": "main = rank_cs( corr_t( dlog(volume), dlog(hfq_close) ) ) where corr_t is the Pearson correlation over the 20 daily changes ending at t (rows t-20..t, ddof=1, zero-variance window gives 0), dlog(volume) = log(volume_t/volume_{t-1}), dlog(hfq_close) = log(hfq_close_t/hfq_close_{t-1}); sign positive means volume and price rises coincide.",
 "challenge": "challenge = rank_cs( corr_t( dlog(amount), dlog(hfq_close) ) ) with the same 20-change window and zero-variance rule; amount is value traded, so this measures price-synchronized turnover in money terms. It tests whether the volume-based co-movement carries information beyond the value-traded version of the same co-movement (a competing liquidity/attention proxy).",
 "timing": "Signal uses rows t-20..t inclusive (20 changes, first possible at row 21). Target is open(t+6)/open(t+1)-1, i.e. entry at the open one day after the signal date and exit five trading days later; adjusted endpoints handled by the evaluator.",
 "sample": "Dynamic CSI500 membership, continuous history: a security is eligible only if in_csi500 and tradable on all 21 lookback rows and at t; cross-sectional Rank IC computed each date with at least 40 names; IC periods 2010-2016, 2017-2021, 2022-2025.",
 "missing": "Any non-finite value in a required field on a lookback row makes the observation missing; a window with fewer than 20 finite changes or zero variance in either series yields correlation 0; names with missing target are dropped by the evaluator.",
 "order": "All cross-sectional ranks are average ranks over eligible names on date t; correlations are computed per security over time before ranking.",
 "controls": "Partial IC regresses the signal on float_mv (log), industry_id dummies and beta proxy (corr of dlog(hfq_close) with equal-weight cross-sectional mean dlog(hfq_close) over the same 20 changes), takes the intercept and residual, and computes Rank IC of the residual. Full IC adds low_turn60 (mean turn over 60 rows), vol10 (std of daily hfq_close returns over 10 rows, ddof=1) and ret5 (hfq_close_t/hfq_close_{t-5}-1) without beta. No portfolio neutralization.",
 "degenerate": "Zero-variance windows, constant cross-sections, or fewer than 40 eligible names on a date are excluded; no winsorization; float64 throughout.",
 "decision": "Main accepted only if all seven hold: mean daily Rank IC >= 0.01; NW t(10) >= 2; all three period mean ICs positive; partial IC positive with t >= 2; full IC positive with t >= 2; main portfolio annual excess positive at both 1x and 2x costs; challenge mean IC positive with t >= 2. Otherwise reject the joint screen. Main is the volume-price co-movement signal; challenge is the amount-price co-movement signal, chosen ex ante as the matched competing proxy."
}