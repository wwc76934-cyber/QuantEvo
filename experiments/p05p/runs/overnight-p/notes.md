{
  "hypothesis": "近期隔夜跳空（open/close-1）的均值方向携带信息：连续正向跳空反映盘后信息流入与买盘承接，未来五日相对收益更高；连续负向跳空反映抛压，未来相对收益更低。故主项取五日平均隔夜跳空的截面排序，预期与未来五日相对收益正相关。 Rival: 竞争性解释是非单调的“跳空幅度”效应：无论方向，只要隔夜跳空幅度大就代表信息冲击与不确定性，随后五日相对收益更低（或更高）。若如此，则取负的绝对均值跳空（幅度越小越好）应同样甚至更好地预测，且主项的符号方向会被幅度效应混淆。两者分离点在于：方向项预测符号随跳空方向翻转，幅度项预测符号与方向无关。",
  "signal": "signed score = rank(mean(hfq_open/hfq_close-1,5)) (5 rows)",
  "challenge": "signed score = rank(-abs(mean(hfq_open/hfq_close-1,5))) (5 rows)",
  "history": "current",
  "min_names": 40,
  "lookback": 5,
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
  "decision": "Only primary portfolio. All seven required. [[\"主项平均秩相关\", \"main.mean_ic ge 0.01\"], [\"主项均值检验\", \"main.nw_t10 ge 2\"], [\"分期方向\", \"main.early_ic gt 0;main.mid_ic gt 0;main.late_ic gt 0\"], [\"部分控制\", \"main.partial_ic gt 0;main.partial_t ge 2\"], [\"完整控制\", \"main.full_ic gt 0;main.full_ctrl_t10 ge 2\"], [\"交易成本\", \"bt.excess_1x gt 0;bt.excess_2x gt 0\"], [\"同样本反证\", \"challenge.mean_ic gt 0;challenge.nw_t10 ge 2\"]] P1={\"purpose\": \"direction\", \"expected\": \"positive\"}"
}