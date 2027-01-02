{
"fields": ["hfq_open", "hfq_close"],
"history": "current",
"lookback": 11,
"min_names": 40,
"target": "open(t+6)/open(t+1)-1",
"hypothesis": "In the dynamic CSI500, the temporal ordering of recent up and down days carries tradable information about relative five-day forward performance. Mechanism: short-term continuation/streak persistence. A stock whose most recent up days are clustered toward the present (recent momentum) and whose down days are pushed into the more distant past should outperform over the next five sessions relative to a stock with the opposite ordering. Competing explanation: the same ordering statistic merely proxies trailing five-day return (ret5), so any predictive content is not incremental to a simple recent-return effect.",
"signal": "For each stock at t, take the last 10 daily adjusted-close returns r_i = hfq_close(i)/hfq_close(i-1)-1 for i in {t-9..t}. Define sign s_i = +1 if r_i>0, -1 if r_i<0, 0 if r_i==0. Compute the recency-weighted sign sum S = sum_{i=1}^{10} w_i * s_i with linearly increasing weights w_i = i (i=1 oldest .. i=10 newest). The signal is S (signed, higher = more recent up days / older down days).",
"timing": "At each t, use hfq_close returns over sessions t-9..t (10 returns, 11 closes). Signal first available at t where 11 closes exist. Forward label open(t+6)/open(t+1)-1 uses hfq_open and is handled by evaluator.",
"timing": "At each t, use hfq_close returns over sessions t-9..t (10 returns, 11 closes). Signal first available at t where 11 closes exist. Forward label open(t+6)/open(t+1)-1 uses hfq_open and is handled by evaluator.",
"sample": "Dynamic CSI500: in_csi500==1 and tradable==1 at t only (current active cross section). Common finite mask across both signals before any cross-sectional operation. Minimum cross section 40; mask both outputs on smaller days.",
"missing": "Complete-case: require all 11 closes (hfq_close) and the forward opens (hfq_open at t+1 and t+6) present for the signal row. Preserve NaN otherwise. No fill.",
"order": "Apply joint mask (active at t, both signals' required fields) first, then compute returns and the weighted sign sum. No cross-sectional scaling.",
"controls": "Evaluator partial = size (float_mv), industry (industry_id), beta. Evaluator full = size, industry, low_turn60, vol10, ret5 (no beta). No additional controls chosen.",
"degenerate": "If any of the 11 hfq_close values is NaN, signal is NaN. If a daily return is exactly 0, s_i=0. If denominator hfq_close is 0, return is NaN.",
"challenge": "Signed recency-weighted sign sum but with DECREASING weights w_i = 11-i (i=1 oldest .. i=10 newest), i.e. S_old = sum_{i=1}^{10} (11-i)*s_i, which up-weights OLDER days. This is a distinct signed formula on the identical sample. If the primary's recency ordering matters, the primary should retain positive IC while the challenge (which rewards old up days / recent down days) should fail the positive-IC hurdle. If both retain positive signal, the ordering direction is not what drives the result (e.g. a common sign-count or ret5 proxy dominates).",
"decision": "Joint proposition passes only if ALL of: primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2; all three period ICs (early 2010-16, mid 2017-21, late 2022-25) positive; partial_ic and full_ic both positive with respective NW t >= 2; annual excess at 1x and 2x strictly positive; AND challenge mean_ic positive with nw_t10 >= 2. Any failed gate rejects the joint proposition, including economic failure even with statistical support. No post hoc sign changes. Select main always."
}
