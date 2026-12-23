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

- **[c1]**（置信度：`low`）短期已实现波动率相对中长期已实现波动率的期限斜率刻画波动聚集与风险状态切换：短期波动相对长期抬升（斜率>0）意味着近期信息冲击集中释放、风险溢价补偿上升，未来五日收益更高；而静态长期波动水平仅反映持续性风险暴露，不含期限结构信息，故斜率在控制长期波动与换手后仍具增量预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23密封留出窗口，5日持有期 · 边界限制：该假设在本样本中未获方向性支持；主项IC与残差IC均未呈现假设预期的正向增量预测力。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（5日/20日已实现波动率比值的截面秩）平均秩相关为负且不显著，NW t(10)为负且绝对值低于2；分期看2023-2024与2025两段平均秩相关均为负，方向不一致为正的门禁未通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项全样本与分期统计，密封留出窗口 · 边界限制：仅反映秩相关预测方向，不构成对波动期限结构机制的因果识别；分期样本量不均衡。
- **[c3]**（置信度：`high`）在控制传统10日波动率与换手等变量后，主项部分控制残差IC为负且t值显著为负，完整控制残差IC为正但t值远低于2，均未达到正且显著的门禁要求；主项与10日波动率、5日收益存在一定秩相关，与低换手60日指标相关性接近零。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_low_turn60` · 适用范围：主项增量残差与相关性诊断 · 边界限制：完整控制残差虽为正但统计上不可区分于零，不能据此宣称存在稳健增量预测力。
- **[c4]**（置信度：`high`）回测层面主项在0x、1x、2x交易成本下超额收益均为负，年化收益、IR与Sharpe均为负，换手负担较高（隐含换手与回测换手均处于高位），1x与2x成本下超额为正的门禁未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项多空/组合回测，76次再平衡，密封留出窗口 · 边界限制：回测结果受成本假设与再平衡频率影响；负超额不能单独归因于信号方向。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义（incremental，预期正向）下对照项（静态20日波动率）平均秩相关为负且NW t(10)显著为负，语义裁决为unknown；同时主项与10日波动率正相关、与低换手60日指标相关性接近零，提示主项信号可能主要承载静态波动水平与短期收益反转的复合暴露，而非独立的期限结构增量信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：反证对照与相关性诊断 · 边界限制：反证语义裁决为unknown，不能据此断言对照项显著为正或主项被完全解释；相关性为秩相关，非因果分解。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过；主项日度秩自相关较高、换手负担显著，且高波动与低波动环境下主项条件IC均为负，表明该信号在控制双周换手成本与不同市场波动环境下的稳健性不足。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.corr_low_turn60` · 适用范围：门禁裁决与条件环境诊断 · 边界限制：门禁未通过仅说明当前设定下不满足预设阈值，不排除其他构造方式或样本外区间存在改进空间。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同持有期下检验波动期限斜率的增量预测力，并采用更严格的换手约束与成本敏感性分析，同时区分静态波动水平与短期反转暴露的贡献。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：未来验证设计 · 边界限制：属于研究建议，非当前证据支持的结论。
