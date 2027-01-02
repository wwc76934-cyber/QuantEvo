{
  "hypothesis": "近期价格在自身20日交易区间内的相对位置（区间位置，0=区间低点，1=区间高点）包含未来五日截面收益信息：位置越高，未来五日收益越高。经济解释是信息扩散与趋势延续——价格接近区间上沿意味着买方持续吸收卖压、近期相对强势得到确认，在流动性充足的中证500成分股中，这种确认在短周期内延续；反之区间下沿反映持续抛压与负面信息尚未出清。该信号是单调的：位置越高预测收益越高。 Rival: 同样本反证：非单调的“区间中部”效应。若价格处于区间中部（位置接近0.5）时未来收益最高，而两端（突破上沿或跌破下沿）收益较低，则说明区间位置的信息是“均值回复/不确定性”而非趋势延续。判别点在于：主项要求位置与未来收益单调正相关（高位置→高收益），反证要求位置偏离中部（|位置-0.5|）与未来收益负相关，即中部优于两端。两者对同一区间位置变量给出方向相反的截面排序，若主项通过而反证不通过，则支持单调趋势解释；若两者都通过则说明存在非线性结构需重新审视。",
  "signal": "signed score = rank((hfq_close - min(hfq_low, 20)) / (max(hfq_high, 20) - min(hfq_low, 20))) (20 rows)",
  "challenge": "signed score = rank(abs((hfq_close - min(hfq_low, 20)) / (max(hfq_high, 20) - min(hfq_low, 20)) - 0.5)) (20 rows)",
  "history": "current",
  "min_names": 40,
  "lookback": 20,
  "fields": [
    "hfq_close",
    "hfq_high",
    "hfq_low"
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