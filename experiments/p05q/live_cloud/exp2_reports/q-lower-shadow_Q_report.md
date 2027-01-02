# 动态中证500中，个股近期日内下影线占全天振幅的比例能否预测未来五日相对（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股近期日内下影线占全天振幅的比例能否预测未来五日相对收益？请自主设计方向、窗口与同样本反证，并检验交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, emax(hfq_high, hfq_low) - emin(hfq_high, hfq_low)), 20))`
- **反证表达式**：`rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, emax(hfq_high, hfq_low) - emin(hfq_high, hfq_low)), 20) - rolling_mean(ret(hfq_close, 5), 20))`
- **回看窗口 / 最小截面 / 成员口径**：25 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -2.87% |
| `bt.beta` | 0.87260 |
| `bt.excess_0x` | 0.60% |
| `bt.excess_1x` | -3.24% |
| `bt.excess_2x` | -6.92% |
| `bt.ir` | -0.54820 |
| `bt.sharpe` | -0.11090 |
| `bt.turnover` | 12.98920 |
| `challenge.causal_high_vol_ic` | 0.02844 |
| `challenge.causal_low_vol_ic` | 0.01289 |
| `challenge.corr_log_float_mv` | -0.06270 |
| `challenge.corr_low_turn60` | 0.19260 |
| `challenge.corr_mom_230_20` | -0.00320 |
| `challenge.corr_ret5` | -0.14950 |
| `challenge.corr_rolling_beta60` | -0.20080 |
| `challenge.corr_vol10` | -0.35590 |
| `challenge.coverage` | 0.89630 |
| `challenge.daily_rank_autocorr` | 0.96180 |
| `challenge.days` | 2425.00000 |
| `challenge.implied_turnover` | 11.00000 |
| `challenge.mean_ic` | 0.01820 |
| `challenge.nw_t10` | 4.45700 |
| `main.causal_high_vol_ic` | -0.01076 |
| `main.causal_low_vol_ic` | 0.00548 |
| `main.corr_log_float_mv` | -0.01420 |
| `main.corr_low_turn60` | 0.19920 |
| `main.corr_mom_230_20` | 0.00090 |
| `main.corr_ret5` | -0.07400 |
| `main.corr_rolling_beta60` | -0.23630 |
| `main.corr_vol10` | -0.29500 |
| `main.coverage` | 0.89630 |
| `main.daily_rank_autocorr` | 0.95360 |
| `main.days` | 2425.00000 |
| `main.full_ctrl_t10` | -5.67100 |
| `main.full_ic` | -0.01208 |
| `main.implied_turnover` | 10.74000 |
| `main.mean_ic` | -0.00006 |
| `main.nw_t10` | -0.01850 |
| `main.partial_ic` | 0.00179 |
| `main.partial_t` | 0.84700 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）在动态中证500成分股中，个股近20个交易日日内下影线占全天振幅的比例越高，代表低位承接越强、抛压吸收越充分，未来5个交易日相对收益越高。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：动态中证500成分股，20日滚动窗口，5日相对收益预测，探索期样本 · 边界限制：该方向假设未获签名指标支持：主项平均秩相关与NW t统计量均未达到正向显著门槛，程序裁决为rejects。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（20日下影线占比秩）的平均秩相关接近零且NW t统计量为负，分期方向不一致（前期为负、后期为正），多项门禁未通过，程序裁决为rejects。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：探索期全样本及2010-2014、2015-2019两个子期 · 边界限制：仅描述签名统计方向与门禁结果，不推断具体成因；样本覆盖度与天数以程序表为准。
- **[c3]**（置信度：`high`）主项在部分控制与完整控制下的残差IC均未达到正向显著门槛，完整控制残差IC为负且t统计量显著为负；同时主项与低换手因子呈正相关、与10日波动率及滚动beta呈负相关。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60` · 适用范围：探索期全样本，控制变量集合 · 边界限制：相关性仅刻画线性关联方向，不构成因果解释；控制变量集合的具体构成以程序配置为准。
- **[c4]**（置信度：`high`）反证项（下影线占比减去20日滚动5日收益均值后取秩）的平均秩相关为正且NW t统计量显著为正，两个子期方向一致为正，反证门禁通过；但主项在1x与2x交易成本下超额均为负，回测年化收益、IR与Sharpe均为负，换手率较高。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover` · 适用范围：探索期反证项与2015-2019双周Top50回测 · 边界限制：反证项显著为正仅作对照参考，不能替代主项门禁；回测结果受引擎与调仓频率设定影响。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）若下影线占比的信号主要反映低波动或低换手特征而非独立的低位承接信息，则其与波动率、换手率的相关性可能解释主项IC的衰减；反证项在剔除滚动收益成分后表现更强，提示原始下影线占比可能混入了与近期收益相关的成分。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`challenge.mean_ic`、`challenge.corr_vol10`、`challenge.corr_low_turn60` · 适用范围：探索期全样本的相关性与反证对比 · 边界限制：此为条件性推测，未做正式中介或分解检验，不能断言机制归属。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项日度秩自相关较高、隐含换手率较高，且与波动率、滚动beta存在明显相关，可能受风格暴露与换手成本拖累；样本仅覆盖探索期，未包含独立验证期，结论外推需谨慎。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.days` · 适用范围：探索期样本与信号稳定性诊断 · 边界限制：自相关与隐含换手为诊断性指标，不能直接等同于实盘换手；未做独立样本外验证。
