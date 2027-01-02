# 隔夜跳空后的日内回吐耦合强度（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股在发生隔夜跳空后当日日内收益朝相反方向回吐的耦合强度（即隔夜涨跌与同日日内修正的负向协同关系）是否具有独立于传统短期反转与换手率的五日预测价值？请自主设计可证伪假设、低换手表达、具有明确金融语义的反证实验，并检验真实双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5) - spearman_corr(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5), turn, 20))`
- **反证表达式**：`rank(rolling_mean(corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5) - spearman_corr(rolling_mean(corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5), turn, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 44 / 反证 44 / 联合 44 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -1.07% |
| `bt.beta` | 0.95230 |
| `bt.excess_0x` | -4.77% |
| `bt.excess_1x` | -9.43% |
| `bt.excess_2x` | -13.86% |
| `bt.ir` | -1.49870 |
| `bt.sharpe` | -0.04990 |
| `bt.turnover` | 19.24480 |
| `challenge.causal_high_vol_ic` | 0.01874 |
| `challenge.causal_low_vol_ic` | 0.00335 |
| `challenge.corr_log_float_mv` | -0.00790 |
| `challenge.corr_low_turn60` | -0.03840 |
| `challenge.corr_mom_230_20` | -0.02100 |
| `challenge.corr_ret5` | 0.00200 |
| `challenge.corr_rolling_beta60` | 0.04030 |
| `challenge.corr_vol10` | 0.05780 |
| `challenge.coverage` | 0.99780 |
| `challenge.daily_rank_autocorr` | 0.96960 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 17.26000 |
| `challenge.mean_ic` | 0.00715 |
| `challenge.nw_t10` | 1.34230 |
| `main.causal_high_vol_ic` | -0.01874 |
| `main.causal_low_vol_ic` | -0.00335 |
| `main.corr_log_float_mv` | 0.00790 |
| `main.corr_low_turn60` | 0.03840 |
| `main.corr_mom_230_20` | 0.02100 |
| `main.corr_ret5` | -0.00200 |
| `main.corr_rolling_beta60` | -0.04030 |
| `main.corr_vol10` | -0.05780 |
| `main.coverage` | 0.99780 |
| `main.daily_rank_autocorr` | 0.96960 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.93200 |
| `main.full_ic` | -0.00645 |
| `main.implied_turnover` | 17.26000 |
| `main.mean_ic` | -0.00715 |
| `main.nw_t10` | -1.34230 |
| `main.partial_ic` | -0.00352 |
| `main.partial_t` | -1.15000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）隔夜跳空与同日日内收益的负向协同（耦合）强度越高，未来五日价格越可能延续日内修正方向，且该预测力独立于传统五日反转与换手率。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设在本样本中未获方向性支持；主项与残差IC均为负，需在更宽样本或不同市场状态下重新检验。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且不显著，NW t(10)为负且绝对值低于常规阈值；分期方向一致为负，未通过主项显著性门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号在评估窗口内的全样本表现 · 边界限制：仅反映该构造与窗口；负向IC的绝对值亦未达到显著水平，不能据此断言存在稳定反向预测力。
- **[c3]**（置信度：`high`）在控制传统短期反转与换手率后，部分控制残差IC与完整控制残差IC均为负且不显著，完整控制t值接近但未达到显著阈值；主项未通过残差门禁。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项对传统五日反转与换手率的增量检验 · 边界限制：残差为负说明控制后无正向增量；不能排除其他未纳入控制变量的共同驱动。
- **[c4]**（置信度：`high`）回测在零成本、1x与2x交易成本下超额收益均为负，换手率与隐含换手均处于较高水平，成本负担显著；程序化裁决为rejects，历史七项门禁均未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir` · 适用范围：双周调仓回测，2023-01-16至2025-12-22执行边界 · 边界限制：负超额在零成本下已存在，成本并非唯一拖累；换手高企使低换手表达未达预期。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证实验（方向取反的对照构造）观测到平均IC为正但NW t(10)未达显著，语义裁决为unknown；这与主项负IC互为镜像，提示主项负向结果可能部分源于构造方向设定而非独立经济机制，但反证亦未显著，无法据此确认方向性竞争解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10` · 适用范围：反证语义检验（direction类） · 边界限制：反证语义裁决为unknown，不能替代正向门禁；镜像符号仅说明方向敏感性，不构成机制证明。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与低换手60日相关性为正，指向更低原始换手；但隐含换手仍高，且与波动率、滚动贝塔等存在中等相关，信号可能部分承载波动与贝塔暴露而非独立耦合信息。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_ret5`、`main.implied_turnover` · 适用范围：信号相关结构与换手特征 · 边界限制：相关性为全样本静态度量，未做时变分解；低换手相关为正仅说明与低换手代理同向，不保证实际换手低。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在高波动子样本中检验耦合信号的增量预测力，并引入更严格的换手约束与行业中性化，以区分波动暴露与独立耦合机制。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.corr_vol10`、`main.coverage` · 适用范围：条件子样本与稳健性扩展 · 边界限制：高/低波动子样本IC均为负且量级有限，扩展检验需先解决方向设定问题。
