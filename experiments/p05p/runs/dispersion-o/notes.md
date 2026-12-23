{
  "hypothesis": "近期日内收益的离散程度（五日简单日收益的样本标准差）刻画个股日内价格路径的噪声与信息不确定性。离散度越高，短期套利与情绪交易越活跃，未来五日相对表现越差，故主项取负号：-rank(std(ret(hfq_close,1),5)) 预测未来五日相对收益更低。经济机制是注意力驱动的高波动溢价反转与流动性补偿：高离散个股吸引噪声交易者，随后价格向基本面回归。 Rival: 非单调替代：绝对均值收益 abs(mean(ret(hfq_close,1),5)) 衡量近期日内漂移的强度而非离散度。若漂移强度（而非波动）驱动未来表现，则绝对均值收益应比标准差更有预测力；两者同向正相关时，区分点在于控制漂移后离散度是否仍有独立预测力，以及替代项是否同样通过同样本反证。",
  "signal": "signed score = rank(std(ret(hfq_close,1),5)) (6 rows)",
  "challenge": "signed score = rank(abs(mean(ret(hfq_close,1),5))) (6 rows)",
  "history": "current",
  "min_names": 40,
  "lookback": 6,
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