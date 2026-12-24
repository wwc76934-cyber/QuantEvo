# 短周期换手激增信号的交易成本归因（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，极短期换手率冲击（5日均换手/60日均换手）在 0x 毛超额与 1x/2x 双周实盘成本之间存在多大成本拖累？请检验平滑结构能否在保留信号的同时实质压降换手率。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-rolling_mean(safe_div(rolling_mean(turn, 5), rolling_mean(turn, 60)), 20))`
- **反证表达式**：`rank(-rolling_mean(safe_div(rolling_mean(turn, 5), rolling_mean(turn, 60)), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 119 / 联合 119 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 0.84% |
| `bt.beta` | 0.91270 |
| `bt.excess_0x` | 0.63% |
| `bt.excess_1x` | -2.69% |
| `bt.excess_2x` | -5.90% |
| `bt.ir` | -0.26060 |
| `bt.sharpe` | 0.03900 |
| `bt.turnover` | 11.19770 |
| `challenge.causal_high_vol_ic` | 0.02885 |
| `challenge.causal_low_vol_ic` | 0.03226 |
| `challenge.corr_log_float_mv` | -0.03200 |
| `challenge.corr_low_turn60` | 0.17780 |
| `challenge.corr_mom_230_20` | -0.00950 |
| `challenge.corr_ret5` | 0.00860 |
| `challenge.corr_rolling_beta60` | -0.04190 |
| `challenge.corr_vol10` | -0.27550 |
| `challenge.coverage` | 0.96760 |
| `challenge.daily_rank_autocorr` | 0.99810 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 3.18000 |
| `challenge.mean_ic` | 0.03155 |
| `challenge.nw_t10` | 3.06990 |
| `main.causal_high_vol_ic` | 0.02922 |
| `main.causal_low_vol_ic` | 0.02479 |
| `main.corr_log_float_mv` | -0.04150 |
| `main.corr_low_turn60` | -0.01870 |
| `main.corr_mom_230_20` | 0.03560 |
| `main.corr_ret5` | -0.02320 |
| `main.corr_rolling_beta60` | 0.03360 |
| `main.corr_vol10` | -0.32290 |
| `main.coverage` | 0.96760 |
| `main.daily_rank_autocorr` | 0.99530 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 1.44700 |
| `main.full_ic` | 0.00787 |
| `main.implied_turnover` | 7.09000 |
| `main.mean_ic` | 0.02571 |
| `main.nw_t10` | 2.79000 |
| `main.partial_ic` | 0.01564 |
| `main.partial_t` | 2.84200 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，5日均换手/60日均换手衡量的极短期换手冲击经方向反转后具有正向选股信息；采用20日滚动均值平滑并配合最外层横截面排名，可在保留反转信号的同时压低换手率至成本可覆盖区间。
  - 依据：`main.mean_ic`、`main.nw_t10`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21，日频信号、双周调仓 · 边界限制：该假设的成本可覆盖部分未获程序化裁决支持；平滑后换手率仍显著高于挑战项，且1x/2x成本下超额为负。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在验证窗口内的平均秩相关为正且NW t(10)高于常规阈值，分期方向一致为正；但完整控制残差IC为正而t值未达门槛，部分控制残差IC为正且t值达标。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项公式 rank(-rolling_mean(safe_div(rolling_mean(turn,5),rolling_mean(turn,60)),20))，验证窗口全样本 · 边界限制：完整控制后信号显著性不足，不能排除与波动率、换手水平等控制变量的共线性解释。
- **[c3]**（置信度：`high`）主项组合在0x成本下毛超额为正，但在1x与2x双周实盘成本下超额均为负，且换手率处于高位；挑战项（60日平滑）的换手率明显低于主项，其平均秩相关与NW t(10)均高于主项。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：双周调仓回测，验证窗口，主项与挑战项对比 · 边界限制：成本假设为双周实盘口径；换手率与超额为组合层面统计，未分解至个股贡献。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）主项信号与低波动、低换手水平等控制变量存在相关性，完整控制后残差IC的t值不显著，提示观测到的选股信息可能部分由波动率或换手水平暴露所解释，而非独立的极短期换手冲击反转效应。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic` · 适用范围：主项信号与常见风格因子的横截面相关及残差检验 · 边界限制：相关性为横截面统计，不能直接确立因果；残差IC不显著也可能源于控制变量过度吸收信号。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为rejects：完整控制残差IC门槛与1x/2x成本下超额为正两项未通过，因此不能声称全部门禁通过；主项平滑方案在成本覆盖方面未达预期。
  - 依据：`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：历史7门禁与程序化裁决结果 · 边界限制：裁决基于验证窗口与给定成本假设，样本期外或不同成本口径下结论可能变化。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应检验更长平滑窗口（如挑战项60日平滑）或换手率约束下的组合构建，并在不同成本假设与样本期外验证成本覆盖能力与信号保留的权衡。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.implied_turnover`、`bt.turnover` · 适用范围：信号平滑参数与成本假设的稳健性检验 · 边界限制：挑战项仅作为稳健性对照，其语义裁决与历史7门禁参考分离，不替代主项裁决。
