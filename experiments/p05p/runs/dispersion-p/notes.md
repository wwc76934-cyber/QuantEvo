{
  "hypothesis": "近期日内收益的离散程度刻画个股信息到达的强度与定价分歧。若日内波动主要反映私有信息被逐步吸收，则高离散个股在随后数日仍处于信息扩散与修正过程中，未来五日相对表现应更好；若波动主要来自噪声交易与流动性冲击，则高离散对应过度反应与后续反转，方向为负。主项取负号，即预测近期日内收益标准差越低（更平稳）的个股未来五日相对表现越好，把高离散解读为噪声与过度反应主导。 Rival: 竞争性解释是信息吸收假说：高日内离散意味着更多信息进入价格，未来五日应继续跑赢，方向与主项相反。非单调替代项用个股日内波动相对自身六十日中枢的偏离绝对值：无论离散过高还是过低，偏离自身常态越远，定价效率越差、未来相对表现越弱，因此该项取负号预测负向。它与主项的区别在于主项是单调的横截面水平效应，替代项是围绕个股自身常态的对称偏离效应；若数据支持替代项而主项不显著，说明关系是非单调的而非单调的波动率溢价或折价。",
  "signal": "signed score = -std(hfq_close/hfq_open-1,5) (5 rows)",
  "challenge": "signed score = -abs(std(hfq_close/hfq_open-1,5)-mean(std(hfq_close/hfq_open-1,5),60)) (64 rows)",
  "history": "current",
  "min_names": 40,
  "lookback": 64,
  "fields": [
    "hfq_close",
    "hfq_open"
  ],
  "target": "open(t+6)/open(t+1)-1",
  "timing": "close t information only. Adjusted open(t+6)/open(t+1)-1",
  "sample": "CSI500 member and tradable (current), joint finite before cross section, floor 40",
  "missing": "No imputation. Full rolling windows including endpoint, shifts use lagged input only.",
  "order": "Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean. Float64 before arithmetic. For sum and mean accumulate each full window separately, oldest to newest in order, no running compensation. Divide once at the end for mean. P1 evaluates signed challenge separately. Intraday open to same close, overnight previous close to open.",
  "controls": "Fixed evaluation contract: target open(t+6)/open(t+1)-1 uses adjusted opens on tradable endpoints. The evaluator handles labels independently after signal construction. No forward availability mask inside signals. Partial includes size, industry, beta. Full includes size, industry, low_turn60, vol10 and ret5 without beta. ret5 is trailing 5-session adjusted close return, low_turn60 is NEGATIVE mean turnover rate, vol10 is SD of ten daily log returns. Controls only residualize signal. The fundamental question is the seven joint historical hurdles, not whether a causal mechanism was proven.",
  "degenerate": "Zero divisors, undefined transforms and constant correlations missing. No epsilon.",
  "decision": "Only primary portfolio. All seven required. [[\"主项平均秩相关\", \"main.mean_ic ge 0.01\"], [\"主项均值检验\", \"main.nw_t10 ge 2\"], [\"分期方向\", \"main.early_ic gt 0;main.mid_ic gt 0;main.late_ic gt 0\"], [\"部分控制\", \"main.partial_ic gt 0;main.partial_t ge 2\"], [\"完整控制\", \"main.full_ic gt 0;main.full_ctrl_t10 ge 2\"], [\"交易成本\", \"bt.excess_1x gt 0;bt.excess_2x gt 0\"], [\"同样本反证\", \"challenge.mean_ic gt 0;challenge.nw_t10 ge 2\"]] P1={\"purpose\": \"robustness\", \"expected\": \"positive\"}"
}