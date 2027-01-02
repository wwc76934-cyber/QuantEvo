# 高频条件切换因子的样本内拟合与跨期稳健性诊断（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，用极短窗口（5日）收益率偏离叠加波动状态条件切换构造反转因子，往往在探索期录得较高指标但在跨期发生剧烈衰减。请研究如何通过结构简约化与跨分期一致性诊断，识别高样本外衰减风险并比较简约版本与条件切换版本的跨期稳健性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-1 * rolling_mean(ret(hfq_close, 5), 20))`
- **反证表达式**：`neutral(-1 * rolling_mean(ts_rank(ret(hfq_close, 5), 20), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 25 / 反证 44 / 联合 44 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.93% |
| `bt.beta` | 1.12460 |
| `bt.excess_0x` | -0.83% |
| `bt.excess_1x` | -4.85% |
| `bt.excess_2x` | -8.70% |
| `bt.ir` | -0.42010 |
| `bt.sharpe` | 0.15300 |
| `bt.turnover` | 15.92760 |
| `challenge.causal_high_vol_ic` | 0.02217 |
| `challenge.causal_low_vol_ic` | -0.00141 |
| `challenge.corr_log_float_mv` | -0.02390 |
| `challenge.corr_low_turn60` | 0.01920 |
| `challenge.corr_mom_230_20` | 0.09540 |
| `challenge.corr_ret5` | -0.25670 |
| `challenge.corr_rolling_beta60` | -0.01020 |
| `challenge.corr_vol10` | -0.07350 |
| `challenge.coverage` | 0.99990 |
| `challenge.daily_rank_autocorr` | 0.97510 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 19.84000 |
| `challenge.mean_ic` | 0.00441 |
| `challenge.nw_t10` | 0.57910 |
| `main.causal_high_vol_ic` | 0.04272 |
| `main.causal_low_vol_ic` | -0.00087 |
| `main.corr_log_float_mv` | -0.15330 |
| `main.corr_low_turn60` | -0.00410 |
| `main.corr_mom_230_20` | -0.03280 |
| `main.corr_ret5` | -0.21400 |
| `main.corr_rolling_beta60` | 0.04790 |
| `main.corr_vol10` | -0.13630 |
| `main.coverage` | 0.99990 |
| `main.daily_rank_autocorr` | 0.98390 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.54000 |
| `main.full_ic` | 0.00406 |
| `main.implied_turnover` | 12.75000 |
| `main.mean_ic` | 0.00989 |
| `main.nw_t10` | 0.99580 |
| `main.partial_ic` | 0.01364 |
| `main.partial_t` | 1.68600 |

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

- **[c1]**（置信度：`medium`）将极短窗（5日）收益偏离仅做单层20日滚动均值平滑（而非ts_rank再套rolling_mean），可在保留反转经济含义的同时降低换手，使0x毛超额覆盖1x成本，并提升跨波动状态IC一致性。
  - 依据：`main.mean_ic`、`main.implied_turnover`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设为研究起点，需以主项与条件切换版本的跨期稳健性比较结果检验；当前程序化裁决为rejects，假设未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（单层20日滚动均值平滑5日收益偏离）在评估窗口内平均秩相关IC为main.mean_ic，NW t(10)为main.nw_t10；完整控制残差IC为main.full_ic，对应t值为main.full_ctrl_t10；部分控制残差IC为main.partial_ic，对应t值为main.partial_t。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项因子，全样本评估窗口 · 边界限制：上述统计量均未达到历史7门禁中IC>=0.01、NW t>=2及残差IC>0且t>=2的阈值，程序化裁决为rejects。
- **[c3]**（置信度：`high`）主项回测在0x、1x、2x交易成本下的超额收益分别为bt.excess_0x、bt.excess_1x、bt.excess_2x，换手为bt.turnover，隐含换手为main.implied_turnover；条件切换版本（challenge）的隐含换手为challenge.implied_turnover，平均IC为challenge.mean_ic，NW t(10)为challenge.nw_t10。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：主项与条件切换版本的回测及IC统计 · 边界限制：0x毛超额为负，1x与2x成本下超额进一步为负，未满足“0x毛超额覆盖1x成本”的假设；换手水平较高，成本吞噬明显。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）主项在2023-2024子期平均IC为负（main 2023_2024 mean_ic），2025子期为正（main 2025 mean_ic）；条件切换版本在2023-2024子期为正（challenge 2023_2024 mean_ic），2025子期为负（challenge 2025 mean_ic）。两版本分期方向均不一致，且反证语义裁决为unknown（observed_mean_ic=challenge.mean_ic，observed_nw_t10=challenge.nw_t10），不能排除跨期衰减源于样本期结构变化或信号不稳定，而非简约化本身。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`challenge.nw_t10`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：跨分期与跨波动状态比较 · 边界限制：反证语义为unknown，无法据此确认增量方向；分期样本量有限，2025子期天数较少，分期IC差异的统计显著性未单独检验。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与条件切换版本均存在高换手（bt.turnover、main.implied_turnover、challenge.implied_turnover），且日度秩自相关较高（main.daily_rank_autocorr、challenge.daily_rank_autocorr），表明信号在日度层面变化有限但换手成本仍显著；同时主项与条件切换版本对波动状态的条件IC方向相反（main.causal_high_vol_ic与main.causal_low_vol_ic、challenge.causal_high_vol_ic与challenge.causal_low_vol_ic），跨状态一致性未获支持。
  - 依据：`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：换手、自相关与波动状态条件IC · 边界限制：换手与成本关系为描述性统计，未做成本敏感性分解；条件IC为分组统计，未控制行业与市值暴露。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续应在独立样本外区间检验单层平滑版本与条件切换版本的换手-成本平衡及分期IC一致性，并针对反证语义为unknown的增量检验补充方向性对照与安慰剂检验，以区分跨期衰减是信号噪声还是结构变化所致。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`challenge.nw_t10`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续研究设计 · 边界限制：当前评估窗口内程序化裁决为rejects，未来测试需在新样本与更长窗口上验证，结论不可外推至当前窗口。
