# 收盘收益率波动率期限斜率与聚集持续性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股短期收盘收益率波动率与中长期波动率之比所刻画的波动聚集/风险状态斜率，是否比静态波动水平更能稳健预测未来五日收益？请重点检验其相对传统 10 日波动率与换手的增量残差，并在控制双周换手成本的前提下分析不同市场波动环境下的表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(log(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 20))))`
- **反证表达式**：`rank(rolling_std(ret(hfq_close, 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -2.23% |
| `bt.beta` | 0.96570 |
| `bt.excess_0x` | -4.72% |
| `bt.excess_1x` | -10.49% |
| `bt.excess_2x` | -15.91% |
| `bt.ir` | -1.41010 |
| `bt.sharpe` | -0.10100 |
| `bt.turnover` | 24.05980 |
| `challenge.causal_high_vol_ic` | -0.01374 |
| `challenge.causal_low_vol_ic` | -0.07880 |
| `challenge.corr_log_float_mv` | 0.07230 |
| `challenge.corr_low_turn60` | -0.55700 |
| `challenge.corr_mom_230_20` | 0.09770 |
| `challenge.corr_ret5` | 0.00710 |
| `challenge.corr_rolling_beta60` | 0.52800 |
| `challenge.corr_vol10` | 0.85280 |
| `challenge.coverage` | 0.99990 |
| `challenge.daily_rank_autocorr` | 0.98100 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.20000 |
| `challenge.mean_ic` | -0.06274 |
| `challenge.nw_t10` | -3.61240 |
| `main.causal_high_vol_ic` | -0.02265 |
| `main.causal_low_vol_ic` | -0.00565 |
| `main.corr_log_float_mv` | 0.00910 |
| `main.corr_low_turn60` | 0.01950 |
| `main.corr_mom_230_20` | -0.01280 |
| `main.corr_ret5` | 0.23070 |
| `main.corr_rolling_beta60` | -0.00440 |
| `main.corr_vol10` | 0.22750 |
| `main.coverage` | 0.99990 |
| `main.daily_rank_autocorr` | 0.75060 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.69400 |
| `main.full_ic` | 0.00254 |
| `main.implied_turnover` | 27.83000 |
| `main.mean_ic` | -0.00985 |
| `main.nw_t10` | -1.37630 |
| `main.partial_ic` | -0.00866 |
| `main.partial_t` | -2.02500 |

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

- **[c1]**（置信度：`medium`）短期已实现波动率相对中长期已实现波动率的期限斜率（短期波动相对长期抬升）刻画波动聚集与风险状态切换，理论上应带来更高的未来五日收益，且该斜率在控制长期波动与换手后仍应保留增量预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，未来五日收益预测 · 边界限制：该假设在本样本中未获实证支持，仅作为待检验的研究假设保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且未达到正显著门槛，NW t(10) 亦为负且绝对值低于 2；在控制长期波动与换手后的部分控制残差 IC 为负且 t 值显著为负，完整控制残差 IC 为正但 t 值远低于 2，说明斜率在控制变量后未呈现稳健的正向增量预测力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本（717 个交易日） · 边界限制：残差 IC 的符号在部分控制与完整控制之间不一致，且均未达到正显著标准。
- **[c3]**（置信度：`high`）主项组合在 0x、1x、2x 交易成本下的超额收益均为负，且随成本上升进一步恶化；主项隐含换手显著高于对照项，换手负担较重，而主项与 60 日换手的相关性接近零，指向其原始换手水平与对照项存在差异。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：回测区间与双周换手成本设定 · 边界限制：超额为负不能单独归因于成本，0x 成本下已为负说明信号本身方向不利。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义检验（incremental，预期方向为正）观测到对照项平均秩相关为负且 NW t(10) 显著为负，语义裁决为 unknown；对照项与 10 日波动率高度相关、与 60 日换手显著负相关（指向更高原始换手），提示主项与对照项共享的静态波动/换手暴露可能主导了观测到的负向关系，而非期限斜率本身的增量信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：反证语义与对照项相关性结构 · 边界限制：反证语义裁决为 unknown，不能据此断言某一机制被唯一证实；相关性为横截面秩相关，非因果识别。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为 rejects，历史七项门禁全部未通过，因此不能声称主项在任何门槛上通过；主项与对照项在 2023-2024 与 2025 两个子期均呈负向且不显著为正，方向一致性要求未满足。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：全样本与子期稳健性 · 边界限制：子期样本天数不等（480 与 237），2025 子期统计功效较低。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在明确区分波动期限斜率与静态波动/换手暴露的正交化框架下，检验斜率在高低波动环境中的条件预测力，并采用更严格的换手约束与成本敏感性分析以复核增量残差符号。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：后续研究设计 · 边界限制：当前样本中高低波动环境下的条件 IC 均为负，尚不足以支持条件性正向假设。
