# 单日成交量变化率脉冲引发的换手成本侵蚀归因（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，基于成交股数变化（volume / rolling_mean(volume, 20) 或 delta(volume, 1)）构造的放量反转信号，请重点归因其在双周 0x 毛超额与 1x/2x 实盘成本之间的收益侵蚀结构，并检验中期平滑能否在保留预测方向的同时将换手率控制在可交易区间。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(volume, rolling_mean(volume, 20)), 60))`
- **反证表达式**：`neutral(-rolling_mean(safe_div(volume, rolling_mean(volume, 20)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 39 / 联合 79 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.92% |
| `bt.beta` | 1.02430 |
| `bt.excess_0x` | -0.67% |
| `bt.excess_1x` | -3.94% |
| `bt.excess_2x` | -7.11% |
| `bt.ir` | -0.60670 |
| `bt.sharpe` | 0.21620 |
| `bt.turnover` | 12.93320 |
| `challenge.causal_high_vol_ic` | 0.02316 |
| `challenge.causal_low_vol_ic` | 0.01184 |
| `challenge.corr_log_float_mv` | -0.00900 |
| `challenge.corr_low_turn60` | -0.05570 |
| `challenge.corr_mom_230_20` | 0.07410 |
| `challenge.corr_ret5` | -0.08280 |
| `challenge.corr_rolling_beta60` | 0.02300 |
| `challenge.corr_vol10` | -0.24110 |
| `challenge.coverage` | 0.99170 |
| `challenge.daily_rank_autocorr` | 0.97720 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 16.21000 |
| `challenge.mean_ic` | 0.01463 |
| `challenge.nw_t10` | 2.38670 |
| `main.causal_high_vol_ic` | 0.02505 |
| `main.causal_low_vol_ic` | 0.02175 |
| `main.corr_log_float_mv` | -0.01150 |
| `main.corr_low_turn60` | 0.08400 |
| `main.corr_mom_230_20` | 0.02450 |
| `main.corr_ret5` | -0.04910 |
| `main.corr_rolling_beta60` | -0.00390 |
| `main.corr_vol10` | -0.25210 |
| `main.coverage` | 0.99170 |
| `main.daily_rank_autocorr` | 0.98770 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.39900 |
| `main.full_ic` | 0.00679 |
| `main.implied_turnover` | 8.05000 |
| `main.mean_ic` | 0.02257 |
| `main.nw_t10` | 3.96580 |
| `main.partial_ic` | 0.02070 |
| `main.partial_t` | 4.02400 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）放量反转信号（成交股数相对20日均量之比取负）在60日中期平滑后仍保留正向预测方向，且换手显著下降，使0x毛超额更可能覆盖1x交易成本；若换手仍高于14x或full_IC明显衰减，则该信号在可交易频率下不可行。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23 sealed_holdout评估窗口 · 边界限制：该假设的可交易性分支已被程序化裁决否定，仅预测方向分支获得支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60日平滑）平均秩相关为正且NW t(10)显著，分期方向一致为正；但完整控制残差IC的t值未达显著门槛，且1x与2x交易成本下超额均为负。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：主项信号全样本sealed_holdout · 边界限制：程序化裁决为rejects，不能声称全部门禁通过；分期方向一致性仅反映符号而非显著性。
- **[c3]**（置信度：`high`）主项换手率处于两位数水平，0x毛超额为负，1x与2x成本下超额进一步恶化，IR为负；中期平滑虽将换手从挑战项水平压低，但未降至可交易区间。
  - 依据：`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：主项与挑战项回测边界内 · 边界限制：换手与超额均为点估计，未提供成本敏感性区间或分年度分解。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）主项IC在加入完整控制后明显衰减，且与10日波动率呈较强负相关、与低换手因子呈正相关，提示预测方向可能部分由波动率/低换手暴露承载，而非独立的放量反转机制；反证语义为aligned（正向稳健），但该语义与历史7门禁的正向对照参考严格分离，不构成对主项可交易性的支持。
  - 依据：`main.full_ic`、`main.partial_ic`、`main.corr_vol10`、`main.corr_low_turn60`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：主项与挑战项因子暴露对比 · 边界限制：相关性为线性秩相关，不能排除非线性或交互效应；反证语义仅用于稳健性，不替代主项门禁裁决。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与挑战项在2023-2024与2025分期表现差异明显，挑战项前期IC接近零而后期显著，说明信号稳定性对样本期敏感；同时日度秩自相关较高，换手估计对再平衡频率与执行假设敏感。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.days`、`challenge.days`、`main.coverage`、`challenge.coverage` · 适用范围：分期与样本覆盖诊断 · 边界限制：分期样本量不均衡，2025期天数较少，分期结论外推需谨慎。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续应检验在更长平滑窗口或换手约束下，完整控制残差IC是否仍显著为正，并做成本敏感性分析以确认0x毛超额能否稳定覆盖1x成本。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`bt.excess_1x` · 适用范围：信号改进与成本稳健性检验 · 边界限制：属于待验证方向，当前证据不支持可交易性结论。
