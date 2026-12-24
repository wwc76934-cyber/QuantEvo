# 单日成交量变化率脉冲引发的换手成本侵蚀归因（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，基于成交股数变化（volume / rolling_mean(volume, 20) 或 delta(volume, 1)）构造的放量反转信号，请重点归因其在双周 0x 毛超额与 1x/2x 实盘成本之间的收益侵蚀结构，并检验中期平滑能否在保留预测方向的同时将换手率控制在可交易区间。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-rolling_mean(safe_div(volume, rolling_mean(volume, 20)), 5))`
- **反证表达式**：`rank(-delta(volume, 1))`
- **回看窗口 / 最小截面 / 成员口径**：主 24 / 反证 2 / 联合 24 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 9.76% |
| `bt.beta` | 0.98170 |
| `bt.excess_0x` | 6.12% |
| `bt.excess_1x` | 0.49% |
| `bt.excess_2x` | -4.85% |
| `bt.ir` | 0.09180 |
| `bt.sharpe` | 0.43730 |
| `bt.turnover` | 20.96200 |
| `challenge.causal_high_vol_ic` | 0.01395 |
| `challenge.causal_low_vol_ic` | 0.00216 |
| `challenge.corr_log_float_mv` | 0.01930 |
| `challenge.corr_low_turn60` | -0.03910 |
| `challenge.corr_mom_230_20` | 0.01670 |
| `challenge.corr_ret5` | -0.03970 |
| `challenge.corr_rolling_beta60` | 0.01140 |
| `challenge.corr_vol10` | 0.04690 |
| `challenge.coverage` | 0.99760 |
| `challenge.daily_rank_autocorr` | -0.23320 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 24.99000 |
| `challenge.mean_ic` | 0.00507 |
| `challenge.nw_t10` | 1.62480 |
| `main.causal_high_vol_ic` | 0.04691 |
| `main.causal_low_vol_ic` | 0.00301 |
| `main.corr_log_float_mv` | -0.00900 |
| `main.corr_low_turn60` | -0.08210 |
| `main.corr_mom_230_20` | 0.06040 |
| `main.corr_ret5` | -0.29890 |
| `main.corr_rolling_beta60` | 0.02260 |
| `main.corr_vol10` | -0.21050 |
| `main.coverage` | 0.99760 |
| `main.daily_rank_autocorr` | 0.92300 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.28400 |
| `main.full_ic` | 0.00142 |
| `main.implied_turnover` | 25.10000 |
| `main.mean_ic` | 0.01385 |
| `main.nw_t10` | 1.54280 |
| `main.partial_ic` | 0.01110 |
| `main.partial_t` | 1.99600 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）在动态中证500成分股中，成交股数相对20日均量的放量强度经5日平滑后，其排序信号与随后5日收益呈正向预测关系（即放量后反转），且该中期平滑可在保留预测方向的同时降低换手率，从而缓解1x/2x实盘成本对双周毛超额的侵蚀。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.daily_rank_autocorr`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，双周调仓 · 边界限制：该假设中“显著降低换手率”与“缓解成本侵蚀”两部分均未获程序化门禁支持：换手率仍处于高位，1x/2x成本下超额未同时为正。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正，但NW t(10)未达到显著性门槛；分期方向一致为正，2025年子期平均秩相关高于2023-2024子期。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号，全样本与两个子期 · 边界限制：仅反映统计显著性不足，不构成对反转机制的因果确认。
- **[c3]**（置信度：`high`）在加入完整控制变量后，主项残差IC大幅下降且t值远低于2，部分控制残差IC的t值亦未达2；同时主项与短期收益、10日波动率呈明显负相关，与20日动量呈正相关。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_mom_230_20` · 适用范围：主项信号，完整控制与部分控制残差检验 · 边界限制：残差IC下降说明预测信息与控制变量存在重叠，但不能据此断定信号完全由控制变量驱动。
- **[c4]**（置信度：`high`）主项在0x成本下双周毛超额为正，但在1x成本下超额接近于零，在2x成本下转为负值；换手率处于高位，隐含换手率与实现换手率量级相近。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项双周回测，76次调仓 · 边界限制：成本侵蚀结构显示毛超额在1x成本下基本被耗尽，2x成本下为负，不支持“成本侵蚀已被缓解”的结论。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证信号（单日成交量变化）的平均秩相关为正但NW t(10)未达显著，其与短期收益的相关方向与主项一致；主项的高日度排序自相关与反证的低自相关形成对照，提示主项预测力可能部分来自平滑带来的低换手与持续性，而非独立的放量反转机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.daily_rank_autocorr`、`main.daily_rank_autocorr`、`challenge.implied_turnover` · 适用范围：主项与反证信号的对照 · 边界限制：反证语义裁决为unknown，不能据此排除放量反转机制，也不能确认替代解释。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t(10)、部分与完整控制残差t值、1x/2x成本超额以及历史第7项对照均未通过，仅主项平均秩相关与分期方向一致两项通过；因此不能声称全部门禁通过或信号具备可交易性。
  - 依据：`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.nw_t10` · 适用范围：历史7项门禁与程序化裁决 · 边界限制：门禁结果为样本内评估结论，不排除在更长样本或不同成本假设下结论变化。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应检验更长的中期平滑窗口或换手约束下的组合构建能否在保持预测方向的同时把换手率压到可交易区间，并在不同成本假设与子期上复核成本侵蚀结构。
  - 依据：`bt.turnover`、`bt.excess_1x`、`bt.excess_2x`、`main.daily_rank_autocorr`、`main.implied_turnover` · 适用范围：信号平滑与组合构建的后续实验 · 边界限制：属于待检验方向，当前证据不支持其有效性。
