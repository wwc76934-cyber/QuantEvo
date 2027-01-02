# 收盘收益率波动率期限斜率与聚集持续性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股短期收盘收益率波动率与中长期波动率之比所刻画的波动聚集/风险状态斜率，是否比静态波动水平更能稳健预测未来五日收益？请重点检验其相对传统 10 日波动率与换手的增量残差，并在控制双周换手成本的前提下分析不同市场波动环境下的表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_std(ret(hfq_close, 1), 10), rolling_std(ret(hfq_close, 1), 60)))`
- **反证表达式**：`rank(rolling_mean(safe_div(rolling_std(ret(hfq_close, 1), 10), rolling_std(ret(hfq_close, 1), 60)), 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 65 / 联合 65 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.32% |
| `bt.beta` | 1.01330 |
| `bt.excess_0x` | -0.98% |
| `bt.excess_1x` | -6.33% |
| `bt.excess_2x` | -11.39% |
| `bt.ir` | -0.72540 |
| `bt.sharpe` | 0.09960 |
| `bt.turnover` | 21.36650 |
| `challenge.causal_high_vol_ic` | -0.03793 |
| `challenge.causal_low_vol_ic` | -0.01550 |
| `challenge.corr_log_float_mv` | 0.04040 |
| `challenge.corr_low_turn60` | 0.02300 |
| `challenge.corr_mom_230_20` | -0.04050 |
| `challenge.corr_ret5` | 0.07230 |
| `challenge.corr_rolling_beta60` | -0.01340 |
| `challenge.corr_vol10` | 0.54560 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.97600 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 19.43000 |
| `challenge.mean_ic` | -0.02104 |
| `challenge.nw_t10` | -2.62070 |
| `main.causal_high_vol_ic` | -0.04060 |
| `main.causal_low_vol_ic` | -0.01453 |
| `main.corr_log_float_mv` | 0.03770 |
| `main.corr_low_turn60` | 0.02990 |
| `main.corr_mom_230_20` | -0.04080 |
| `main.corr_ret5` | 0.13400 |
| `main.corr_rolling_beta60` | -0.01620 |
| `main.corr_vol10` | 0.61310 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.90580 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 3.40000 |
| `main.full_ic` | 0.01949 |
| `main.implied_turnover` | 21.51000 |
| `main.mean_ic` | -0.02097 |
| `main.nw_t10` | -2.50630 |
| `main.partial_ic` | -0.01640 |
| `main.partial_t` | -3.09300 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）短期/中长期收盘收益波动率之比刻画的波动聚集斜率，在控制静态波动水平与换手后，对未来5日收益具有正向增量信息，且换手成本可控。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外评估窗口 · 边界限制：该假设在本次评估中未获支持：主项平均秩相关为负且显著，完整控制残差虽为正但主项方向与成本检验均不满足。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且NW t统计量显著为负，两个子期方向均为负；部分控制残差IC为负且t显著为负，而完整控制残差IC为正且t统计量达到显著水平，方向与主项相反。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项因子在sealed_holdout窗口的秩相关与残差检验 · 边界限制：完整控制残差为正但主项与部分控制残差为负，说明增量方向依赖控制集设定，不能据此声称主项整体有效。
- **[c3]**（置信度：`high`）回测在0x、1x与2x交易成本下超额收益均为负，换手水平较高，IR与Sharpe均偏弱；程序化门禁裁决为rejects，历史七项门禁中仅完整控制残差一项通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe`、`bt.ann_return`、`bt.beta` · 适用范围：主项策略回测与门禁裁决 · 边界限制：高换手叠加负超额意味着成本负担不可忽视；裁决为rejects，不能声称全部门禁通过。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义检验（incremental，预期方向为正）观测到平均IC为负且NW t显著为负，语义裁决为unknown；这与主项负IC一致，提示波动聚集斜率可能主要承载与静态波动水平高度相关的反向信息，而非独立的增量正向信号。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`challenge.corr_vol10`、`main.corr_ret5` · 适用范围：反证语义与相关性结构 · 边界限制：反证语义裁决为unknown，且相关性为秩相关，不能直接推断因果或唯一机制。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与10日波动率秩相关较高，且与60日低换手相关性为正（指向更低原始换手），但与短期收益相关性为正；这些相关结构使主项信号难以与静态波动水平及短期反转/动量暴露清晰分离，限制了增量解释力。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.corr_rolling_beta60` · 适用范围：因子相关结构与增量可辨识性 · 边界限制：相关性仅刻画线性/秩关联，未做正式正交化分解；corr_low_turn60为正仅指向更低原始换手，不等同于成本可控。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在严格正交化静态波动水平与换手后，检验波动聚集斜率在高低波动环境下的条件IC与成本后超额，并复核完整控制残差为正与主项为负的方向分歧来源。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：后续验证设计 · 边界限制：当前高低波动环境IC均为负，尚不能确认条件性正向增量。
