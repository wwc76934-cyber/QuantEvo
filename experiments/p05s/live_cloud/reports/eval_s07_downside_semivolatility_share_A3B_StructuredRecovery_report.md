# 下跌日负收益振幅占总收益波动之比（下行风险份额）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内下跌日负收益率绝对值累计（或下行半波动）占全部交易日绝对收益率累计之比，是否比无方向总波动率更能捕捉恐慌抛压与下行风险补偿？请明确控制传统 10 日波动率与短期反转，设计反证并评估费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(rolling_sum(negative(ret(hfq_close, 1)), 20), 60), rolling_mean(rolling_sum(abs(ret(hfq_close, 1)), 20), 60)) - rolling_std(ret(hfq_close, 1), 10) - ret(hfq_close, 5))`
- **反证表达式**：`rank(safe_div(rolling_sum(negative(ret(hfq_close, 1)), 60), rolling_sum(abs(ret(hfq_close, 1)), 60)) - spearman_corr(ret(hfq_close, 1), lag(ret(hfq_close, 1), 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 61 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.36% |
| `bt.beta` | 0.92590 |
| `bt.excess_0x` | -0.24% |
| `bt.excess_1x` | -3.54% |
| `bt.excess_2x` | -6.73% |
| `bt.ir` | -0.26260 |
| `bt.sharpe` | 0.23080 |
| `bt.turnover` | 12.95020 |
| `challenge.causal_high_vol_ic` | 0.01507 |
| `challenge.causal_low_vol_ic` | 0.01541 |
| `challenge.corr_log_float_mv` | -0.07950 |
| `challenge.corr_low_turn60` | 0.04170 |
| `challenge.corr_mom_230_20` | -0.07240 |
| `challenge.corr_ret5` | -0.08370 |
| `challenge.corr_rolling_beta60` | -0.00650 |
| `challenge.corr_vol10` | -0.07270 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.93000 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 13.75000 |
| `challenge.mean_ic` | 0.01532 |
| `challenge.nw_t10` | 1.68110 |
| `main.causal_high_vol_ic` | 0.06110 |
| `main.causal_low_vol_ic` | 0.01527 |
| `main.corr_log_float_mv` | -0.28120 |
| `main.corr_low_turn60` | 0.16570 |
| `main.corr_mom_230_20` | -0.32630 |
| `main.corr_ret5` | -0.48680 |
| `main.corr_rolling_beta60` | -0.04130 |
| `main.corr_vol10` | -0.30120 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.93490 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.37300 |
| `main.full_ic` | -0.00312 |
| `main.implied_turnover` | 7.91000 |
| `main.mean_ic` | 0.02658 |
| `main.nw_t10` | 1.78450 |
| `main.partial_ic` | 0.01847 |
| `main.partial_t` | 2.11300 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）个股过去20日下跌日负收益率绝对值累计占全部绝对收益率累计之比，在剔除10日波动率与5日短期反转的逐元素共同变异后，仍能正向预测未来5日收益；该下行占比反映恐慌抛压后的风险补偿，而非单纯低波或反转暴露。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，未来5日收益预测 · 边界限制：该假设仅部分获得证据支持：部分控制残差显著为正，但完整控制残差转负且不显著，且主项NW t(10)未达2.0阈值，因此不能视为已确立。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正，但NW t(10)未达到常规显著性门槛；在仅控制部分变量时残差IC为正且t值超过门槛，而在同时控制10日波动率与5日短期反转的完整控制下，残差IC转为负值且t值为负、不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本评估窗口 · 边界限制：主项IC为正但统计显著性不足；完整控制后增量信息消失并反向，说明主项预测力对控制变量设定敏感。
- **[c3]**（置信度：`high`）主项组合在零成本下超额为负，在1倍与2倍交易成本下超额进一步为负；组合年化收益为正但风险调整后表现弱于基准，换手率处于较高水平，隐含换手亦高，费后表现不具吸引力。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项组合回测，2023-01至2025-12 · 边界限制：零成本超额已为负，成本并非唯一拖累；高换手进一步放大成本负担，但无法据此区分信号本身无效与执行摩擦的相对贡献。

### 竞争解释与反证分析

- **[c4]**（置信度：`low`）一种与数据相容的竞争性解释是：主项的正向预测力可能部分来自其对短期反转与低波暴露的代理，而非独立的下行恐慌抛压补偿；主项与5日收益、10日波动率及中期动量均呈明显负相关，且与低换手呈正相关，完整控制反转与波动率后残差IC转负。但残差比较本身不足以确立唯一因果驱动或归因份额，该解释仅为待检验的竞争性假说。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_mom_230_20`、`main.corr_low_turn60`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项与常见风格因子的横截面相关性及完整控制残差 · 边界限制：相关性为横截面秩相关，不能直接等同于因果归因；完整控制残差为负也可能源于控制变量与主项共线性导致的估计不稳定，归因份额无法由残差比较唯一确定。
- **[c5]**（置信度：`medium`）反证项（60日下行占比减去20日收益自相关）的平均秩相关为正但NW t(10)未达显著，其增量语义判定为未知；反证项与10日波动率、5日收益及中期动量同样呈负相关，与低换手呈弱正相关，未能提供独立于传统波动与反转暴露的增量证据。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_ret5`、`challenge.corr_mom_230_20`、`challenge.corr_low_turn60`、`challenge.implied_turnover` · 适用范围：反证项全样本评估窗口 · 边界限制：反证语义判定为unknown，不能据此宣称反证通过或失败；反证项与主项构造不同，二者不可直接互相替代。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t(10)未达门槛、完整控制残差未达门槛、1倍与2倍成本下超额均为负，历史第7项对照参考亦未通过；因此不能声称全部门禁通过，主项假设未获整体验证。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：统一协议E_R门禁裁决 · 边界限制：门禁为多条件合取，单项未过即整体拒绝；该裁决不排除在特定子样本或参数设定下存在局部信号。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更严格的行业与市值中性化框架下，检验下行占比在剔除反转与波动率后的增量信息，并采用换手惩罚或更长持有期降低交易成本，以区分信号衰减与成本侵蚀。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`main.implied_turnover`、`main.corr_log_float_mv` · 适用范围：后续研究设计建议 · 边界限制：仅为研究设计建议，未在本次评估中实施，结论待验证。
