# 日内开收盘收益反转信号的衰减半衰期与换手成本平衡（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，日内收益率（close/open - 1）的短期滚动均值通常伴随极高换手率。请研究不同平滑周期下 0x→1x 交易成本拖累的变化规律，判断其毛超额是否足以覆盖双周调仓摩擦，若不能覆盖须如实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-rolling_mean(hfq_close / hfq_open - 1, 40))`
- **反证表达式**：`rank(-rolling_mean(hfq_close / hfq_open - 1, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 20 / 联合 40 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.09% |
| `bt.beta` | 1.05370 |
| `bt.excess_0x` | 2.37% |
| `bt.excess_1x` | -1.04% |
| `bt.excess_2x` | -4.34% |
| `bt.ir` | -0.00790 |
| `bt.sharpe` | 0.31560 |
| `bt.turnover` | 13.02310 |
| `challenge.causal_high_vol_ic` | 0.07549 |
| `challenge.causal_low_vol_ic` | 0.01649 |
| `challenge.corr_log_float_mv` | -0.17880 |
| `challenge.corr_low_turn60` | 0.09840 |
| `challenge.corr_mom_230_20` | -0.03740 |
| `challenge.corr_ret5` | -0.38030 |
| `challenge.corr_rolling_beta60` | -0.01740 |
| `challenge.corr_vol10` | -0.24170 |
| `challenge.coverage` | 0.99990 |
| `challenge.daily_rank_autocorr` | 0.93650 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 13.17000 |
| `challenge.mean_ic` | 0.03106 |
| `challenge.nw_t10` | 2.42990 |
| `main.causal_high_vol_ic` | 0.06805 |
| `main.causal_low_vol_ic` | 0.02408 |
| `main.corr_log_float_mv` | -0.24480 |
| `main.corr_low_turn60` | 0.16960 |
| `main.corr_mom_230_20` | -0.21030 |
| `main.corr_ret5` | -0.24360 |
| `main.corr_rolling_beta60` | -0.02290 |
| `main.corr_vol10` | -0.26530 |
| `main.coverage` | 0.99990 |
| `main.daily_rank_autocorr` | 0.96820 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.82800 |
| `main.full_ic` | 0.00599 |
| `main.implied_turnover` | 6.89000 |
| `main.mean_ic` | 0.03494 |
| `main.nw_t10` | 2.62450 |
| `main.partial_ic` | 0.02056 |
| `main.partial_t` | 2.65400 |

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

- **[c1]**（置信度：`medium`）日内收益（close/open-1）的短期滚动均值在探索集呈负向预测力，取负号后方向转正；将平滑窗口由20日延长至40日可降低信号抖动与双周换手，使0x毛超额转正，并检验其是否足以覆盖1x双周调仓摩擦；若40日平滑后1x费后仍为负，则证伪该机制在成本后不可交易。
  - 依据：`main.mean_ic`、`main.nw_t10`、`bt.excess_0x`、`bt.excess_1x`、`bt.turnover` · 适用范围：动态中证500成分股，sealed_holdout评估窗口2023-01-09至2025-12-23，主项40日平滑与对照20日平滑 · 边界限制：该假设为研究设计层面的先验陈述，其成本后可交易性结论需由后续实证事实检验；平滑窗口仅比较20日与40日两档，未覆盖其他周期。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（40日平滑、取负号）在评估窗口内平均秩相关为正且NW t(10)超过2，分期方向一致为正；对照项（20日平滑）平均秩相关亦为正且NW t(10)超过2，但数值低于主项。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：主项与对照项在sealed_holdout全样本的秩相关统计 · 边界限制：分期统计显示2023-2024子期NW t(10)未达2，显著性主要由2025子期贡献，样本期稳定性有限。
- **[c3]**（置信度：`high`）主项在部分控制下残差IC为正且t值超过2，但在完整控制下残差IC虽为正而t值未达2；主项0x毛超额为正，1x与2x成本下超额均为负，换手率处于高位。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：主项在完整控制残差与三档成本下的回测统计 · 边界限制：完整控制残差t值未达门槛，说明信号增量信息在控制常见风格与流动性因子后不稳健；成本档位为离散0x/1x/2x，未刻画成本连续变化。
- **[c4]**（置信度：`high`）主项换手率与隐含换手率均处于高位，40日平滑相对20日对照降低了隐含换手率，但绝对水平仍高；程序化裁决为rejects，历史七项门禁中完整控制残差与1x/2x成本超额两项未通过。
  - 依据：`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：主项与对照项换手及门禁裁决结果 · 边界限制：rejects裁决意味着不能声称全部门禁通过；换手降低幅度有限，未改变成本后为负的结论。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义检验方向对齐且显著为正，提示主项预测力可能部分来自与高波动、低换手、短期反转等已知因子的共同暴露，而非独立的日内过度反应机制；主项与波动率、短期收益、动量等因子的相关性亦支持这一竞争性解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_low_turn60`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：反证语义与因子相关性层面的竞争性解释 · 边界限制：相关性为线性秩相关，不能排除非线性或条件性独立信息；反证语义仅作方向性参考，不替代完整控制残差检验。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）完整控制残差IC的t值未达门槛且1x/2x成本超额为负，表明该机制在成本后不可交易；同时平滑窗口仅比较20日与40日，未系统扫描更宽周期，且分期显著性集中于后段子期。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.mean_ic`、`challenge.mean_ic` · 适用范围：研究结论的稳健性与外推边界 · 边界限制：结论受限于动态中证500成分股与双周调仓设定，不能直接外推至其他指数、调仓频率或成本结构。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更宽平滑周期网格上检验换手与毛超额的权衡曲线，并在更细成本档位与不同调仓频率下复核1x费后超额是否转正，同时检验对波动率与短期反转因子的正交化后残差预测力。
  - 依据：`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`main.partial_ic`、`main.full_ic` · 适用范围：成本后可交易性与因子正交化的后续检验设计 · 边界限制：属于研究设计建议，尚未在现有证据包中执行。
