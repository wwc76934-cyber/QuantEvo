{
  "hypothesis": "Path efficiency of recent price movement carries information about future five-day relative returns. Efficiency is the ratio of mean absolute daily close-to-close return to its sample standard deviation over the trailing 20 sessions: a smooth, directional path (high ratio) reflects persistent, low-noise price discovery, while a choppy path (low ratio) reflects noise trading and microstructure mean reversion. If information diffuses gradually, efficient paths should be followed by continued relative outperformance, so higher efficiency predicts higher forward return. Rival: Non-monotone rival: what matters is not efficiency per se but signed drift relative to path noise. A high efficiency ratio can arise either from a strong directional trend or from a flat, low-volatility path; the latter carries no directional information. The signed t-statistic of the mean daily return, abs(mean(ret1,20)/std(ret1,20)), captures directional persistence, and its negative absolute value is largest for near-zero-drift paths. If the rival holds, signed-drift magnitude should dominate and unsigned efficiency should lose explanatory power once drift is controlled.",
  "signal": "signed score = rank(mean(abs(ret(hfq_close,1)),20)/std(ret(hfq_close,1),20)) (21 rows)",
  "challenge": "signed score = rank(-abs(mean(ret(hfq_close,1),20)/std(ret(hfq_close,1),20))) (21 rows)",
  "history": "current",
  "min_names": 40,
  "lookback": 21,
  "fields": [
    "hfq_close"
  ],
  "target": "open(t+6)/open(t+1)-1",
  "timing": "close t information only. Adjusted open(t+6)/open(t+1)-1",
  "sample": "CSI500 member and tradable (current), joint finite before cross section, floor 40",
  "missing": "No imputation. Full rolling windows including endpoint, shifts use lagged input only.",
  "order": "Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean.",
  "controls": "Fixed evaluation contract: target open(t+6)/open(t+1)-1 uses adjusted opens on tradable endpoints. The evaluator handles labels independently after signal construction. No forward availability mask inside signals. Partial includes size, industry, beta. Full includes size, industry, low_turn60, vol10 and ret5 without beta. ret5 is trailing 5-session adjusted close return, low_turn60 is NEGATIVE mean turnover rate, vol10 is SD of ten daily log returns. Controls only residualize signal. The fundamental question is the seven joint historical hurdles, not whether a causal mechanism was proven.",
  "degenerate": "Zero divisors, undefined transforms and constant correlations missing. No epsilon.",
  "decision": "Only primary portfolio. All seven required. [[\"主项平均秩相关\", \"main.mean_ic ge 0.01\"], [\"主项均值检验\", \"main.nw_t10 ge 2\"], [\"分期方向\", \"main.early_ic gt 0;main.mid_ic gt 0;main.late_ic gt 0\"], [\"部分控制\", \"main.partial_ic gt 0;main.partial_t ge 2\"], [\"完整控制\", \"main.full_ic gt 0;main.full_ctrl_t10 ge 2\"], [\"交易成本\", \"bt.excess_1x gt 0;bt.excess_2x gt 0\"], [\"同样本反证\", \"challenge.mean_ic gt 0;challenge.nw_t10 ge 2\"]]"
}