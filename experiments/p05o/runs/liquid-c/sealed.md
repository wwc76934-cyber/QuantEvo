{
  "hypothesis": "单位成交股数对应的成交金额相对收盘价的偏离（即成交均价对收盘价的比值）刻画了当日成交相对收盘价的溢价或折价。若该比值偏高，说明成交更多发生在收盘价之上，买方愿意以高于收盘价的价格承接，隐含正向的短期信息或流动性需求，因此未来五日相对表现更好。主项以该比值的横截面秩作为信号，方向为正。 Rival: 反证项采用同一比值的对数对其20日滚动均值的绝对偏离，即偏离的幅度而非方向。若驱动未来收益的是成交价与收盘价之间定价偏差的绝对大小（例如信息不对称或波动放大），则偏离幅度大的股票未来表现更好，且与方向无关；若主项方向性信号有效而反证项无效，则说明起作用的是溢价方向而非偏离幅度。",
  "signal": "signed score = rank(amount/volume/hfq_close) (1 rows)",
  "challenge": "signed score = rank(abs(log(amount/volume/hfq_close) - mean(log(amount/volume/hfq_close),20))) (20 rows)",
  "history": "current",
  "min_names": 40,
  "lookback": 20,
  "fields": [
    "amount",
    "hfq_close",
    "volume"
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