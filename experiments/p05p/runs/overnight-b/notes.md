{
  "hypothesis": "核心假设是：隔夜跳空混合了信息冲击与注意力驱动的情绪溢价；近期平均向上跳空越强，越可能反映难以在随后数日延续的乐观定价，未来五日相对收益越低，因此以负的平均隔夜跳空作为主信号时，数值越高（近期跳空越弱或越偏负）预期未来相对收益越高。该机制强调跳空方向和一阶位置，而不只是波动大小；调整后开盘与昨收的缺口剔除了日内走势，能较干净地隔离隔夜信息与情绪成分，但也受复权价差、集合竞价流动性和停牌缺失影响。 Rival: 竞争解释是非单调的幅度机制：无论向上还是向下，大幅隔夜跳空都意味着更高的信息不确定性、注意力峰值和流动性补偿需求，未来五日可能向温和区域回补，因而近期平均跳空绝对幅度越小（越接近零）的股票预期相对收益越高；这会形成以零为中心的倒U型关系。它与主假设的关键分野在大幅负向跳空：主假设预期其随后反弹并相对占优，竞争解释则预期其因不确定性仍相对落后；两者只有在把正负尾部与中间区域同时纳入比较时才能区分，不能仅凭主项显著就宣称方向机制成立。",
  "signal": "signed score = rank(-mean((hfq_open/lag(hfq_close,1)-1),10)) (11 rows)",
  "challenge": "signed score = rank(-abs(mean((hfq_open/lag(hfq_close,1)-1),10))) (11 rows)",
  "history": "continuous",
  "min_names": 40,
  "lookback": 11,
  "fields": [
    "hfq_close",
    "hfq_open"
  ],
  "target": "open(t+6)/open(t+1)-1",
  "timing": "close t information only. Adjusted open(t+6)/open(t+1)-1",
  "sample": "CSI500 member and tradable (continuous), joint finite before cross section, floor 40",
  "missing": "No imputation. Full rolling windows including endpoint, shifts use lagged input only.",
  "order": "Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean. Float64 before arithmetic. For sum and mean accumulate each full window separately, oldest to newest in order, no running compensation. Divide once at the end for mean. P1 evaluates signed challenge separately. Intraday open to same close, overnight previous close to open.",
  "controls": "Fixed evaluation contract: target open(t+6)/open(t+1)-1 uses adjusted opens on tradable endpoints. The evaluator handles labels independently after signal construction. No forward availability mask inside signals. Partial includes size, industry, beta. Full includes size, industry, low_turn60, vol10 and ret5 without beta. ret5 is trailing 5-session adjusted close return, low_turn60 is NEGATIVE mean turnover rate, vol10 is SD of ten daily log returns. Controls only residualize signal. The fundamental question is the seven joint historical hurdles, not whether a causal mechanism was proven.",
  "degenerate": "Zero divisors, undefined transforms and constant correlations missing. No epsilon.",
  "decision": "Only primary portfolio. All seven required. [[\"主项平均秩相关\", \"main.mean_ic ge 0.01\"], [\"主项均值检验\", \"main.nw_t10 ge 2\"], [\"分期方向\", \"main.early_ic gt 0;main.mid_ic gt 0;main.late_ic gt 0\"], [\"部分控制\", \"main.partial_ic gt 0;main.partial_t ge 2\"], [\"完整控制\", \"main.full_ic gt 0;main.full_ctrl_t10 ge 2\"], [\"交易成本\", \"bt.excess_1x gt 0;bt.excess_2x gt 0\"], [\"同样本反证\", \"challenge.mean_ic gt 0;challenge.nw_t10 ge 2\"]] P1={\"purpose\": \"competition\", \"expected\": \"positive\"}"
}