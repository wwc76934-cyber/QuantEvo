# 短周期换手激增信号的交易成本归因（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，极短期换手率冲击（5日均换手/60日均换手）在 0x 毛超额与 1x/2x 双周实盘成本之间存在多大成本拖累？请检验平滑结构能否在保留信号的同时实质压降换手率。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(rolling_mean(turn, 20), rolling_mean(turn, 120)), 20))`
- **反证表达式**：`rank(-rolling_mean(safe_div(rolling_mean(turn, 10), rolling_mean(turn, 60)), 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 139 / 反证 64 / 联合 139 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.41% |
| `bt.beta` | 0.92430 |
| `bt.excess_0x` | 0.31% |
| `bt.excess_1x` | -2.14% |
| `bt.excess_2x` | -4.52% |
| `bt.ir` | -0.28040 |
| `bt.sharpe` | 0.06750 |
| `bt.turnover` | 8.29470 |
| `challenge.causal_high_vol_ic` | 0.03519 |
| `challenge.causal_low_vol_ic` | 0.01780 |
| `challenge.corr_log_float_mv` | -0.04760 |
| `challenge.corr_low_turn60` | -0.06780 |
| `challenge.corr_mom_230_20` | 0.05540 |
| `challenge.corr_ret5` | -0.05960 |
| `challenge.corr_rolling_beta60` | 0.04260 |
| `challenge.corr_vol10` | -0.38110 |
| `challenge.coverage` | 0.96240 |
| `challenge.daily_rank_autocorr` | 0.99050 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 11.61000 |
| `challenge.mean_ic` | 0.02142 |
| `challenge.nw_t10` | 2.43230 |
| `main.causal_high_vol_ic` | 0.01593 |
| `main.causal_low_vol_ic` | 0.01791 |
| `main.corr_log_float_mv` | -0.05770 |
| `main.corr_low_turn60` | 0.13740 |
| `main.corr_mom_230_20` | -0.03700 |
| `main.corr_ret5` | 0.01180 |
| `main.corr_rolling_beta60` | -0.00400 |
| `main.corr_vol10` | -0.21170 |
| `main.coverage` | 0.96240 |
| `main.daily_rank_autocorr` | 0.99790 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 1.33600 |
| `main.full_ic` | 0.00615 |
| `main.implied_turnover` | 3.68000 |
| `main.mean_ic` | 0.01750 |
| `main.nw_t10` | 3.44510 |
| `main.partial_ic` | 0.01508 |
| `main.partial_t` | 3.32500 |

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

- **[c1]**（置信度：`medium`）将极短期换手冲击（20日均换手/120日均换手）做更长窗口平滑并行业中性化后，横截面负向预测力应得以保留，同时日度换手抖动与隐含换手率应显著低于短窗口版本，从而在双周调仓下覆盖1x交易成本。
  - 依据：`main.mean_ic`、`main.daily_rank_autocorr`、`main.implied_turnover`、`challenge.implied_turnover`、`bt.turnover` · 适用范围：动态中证500成分股，2020-01-16至2022-12-21验证窗口，双周调仓 · 边界限制：该假设的核心成本覆盖部分在本样本中未被支持；平滑确实降低了换手，但未转化为正的成本后超额。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在验证窗口内具有正向横截面秩相关预测力，Newey-West t统计量超过常规阈值，且两个子期方向一致为正；挑战项（更短窗口）的平均秩相关与t统计量同样为正，但日度秩自相关与隐含换手率均高于主项。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.daily_rank_autocorr`、`main.implied_turnover`、`challenge.mean_ic`、`challenge.nw_t10`、`challenge.daily_rank_autocorr`、`challenge.implied_turnover` · 适用范围：主项与挑战项在验证窗口的IC与换手统计 · 边界限制：IC为正仅说明排序信息存在，不等价于成本后可交易收益；子期t统计量在2022年低于2。
- **[c3]**（置信度：`high`）在完整控制变量集合下，主项残差IC虽仍为正，但其t统计量未达到2的门槛；部分控制残差IC及其t统计量则达到门槛。回测层面，0x毛超额为正，但在1x与2x双周成本下超额转为负，且换手率处于较高水平，程序化门禁裁决为rejects。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：完整控制残差与成本后超额的门禁检验 · 边界限制：门禁未通过意味着不能声称信号在完整控制与实盘成本下成立；0x毛超额为正不代表可执行。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）主项与低波动风格因子存在明显负相关，且与低换手因子的相关性为正；因此主项的部分预测力可能来自低波动/低换手风格的暴露而非独立的换手冲击信息。反证项（更短窗口版本）在因果高/低波动IC上均显著为正，提示该家族信号与波动结构存在共同成分，需以完整控制残差与成本后超额来区分独立alpha与风格重叠。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：风格重叠与反证语义的竞争性解释 · 边界限制：相关性为横截面统计，不能直接证明因果归属；反证语义与历史门禁参考严格分离，不替代正向门禁结论。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）本评估仅覆盖单一验证窗口与单一指数成分域，样本期较短且子期t统计量在后期走弱；成本模型为双周调仓的1x/2x线性假设，未刻画冲击成本、容量与借券约束，因此成本拖累的绝对值与可执行性结论存在外推风险。
  - 依据：`main.days`、`main.coverage`、`bt.turnover`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：样本窗口、成本假设与容量约束 · 边界限制：未做跨指数、跨市场状态与更长样本的稳健性检验。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应检验在完整控制变量下残差IC的稳定性，并测试更长平滑窗口或换手惩罚优化能否在保持IC的同时把隐含换手率压到成本可覆盖区间，同时做分年度与不同调仓频率的敏感性分析。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.implied_turnover`、`bt.turnover`、`bt.excess_1x` · 适用范围：信号改进与成本可行性验证 · 边界限制：属于待验证方向，尚无本样本内的实证支持。
