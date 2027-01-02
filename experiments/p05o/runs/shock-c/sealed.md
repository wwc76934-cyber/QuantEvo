{
  "hypothesis": "近期换手率相对中期基准的突然放大（5日均换手/60日均换手）反映信息到达与关注度冲击，在动态中证500成分股中具有短期持续性，未来五日相对收益更高；该关系在控制规模、行业、beta及低换手、波动、反转后仍成立。 Rival: 换手率突变本身不携带方向信息，只是流动性/关注度噪声；真正起作用的是换手率水平（低换手溢价）与短期反转，突变幅度越大反而伴随过度反应后的回撤，因此非单调的\"突变幅度越小越好\"或突变与未来收益无稳定关系。",
  "signal": "signed score = rank(mean(turn,5)/mean(turn,60)) (60 rows)",
  "challenge": "signed score = rank(-abs(mean(turn,5)/mean(turn,60)-1)) (60 rows)",
  "history": "current",
  "min_names": 40,
  "lookback": 60,
  "fields": [
    "turn"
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