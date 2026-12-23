{
  "hypothesis": "隔夜跳空幅度（|开盘/前收-1|）的20日平均刻画信息冲击与定价不确定性。跳空越大，短期价格发现越不充分、投资者分歧越大，未来五日相对收益越高（信息扩散与风险补偿）。 Rival: 非线性替代：跳空幅度与未来收益呈倒U型，极小跳空（无信息）与极大跳空（过度反应/流动性冲击）均对应较低收益，中等跳空最优。若主项单调为正而替代项在同样本上不显著或方向相反，则支持线性信息扩散解释而非倒U型。",
  "signal": "signed score = rank(mean(abs(ret(hfq_open,1)-ret(hfq_close,1)),20)) (21 rows)",
  "challenge": "signed score = rank(-abs(mean(abs(ret(hfq_open,1)-ret(hfq_close,1)),20)-mean(mean(abs(ret(hfq_open,1)-ret(hfq_close,1)),20),40))) (60 rows)",
  "history": "current",
  "min_names": 40,
  "lookback": 60,
  "fields": [
    "hfq_close",
    "hfq_open"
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