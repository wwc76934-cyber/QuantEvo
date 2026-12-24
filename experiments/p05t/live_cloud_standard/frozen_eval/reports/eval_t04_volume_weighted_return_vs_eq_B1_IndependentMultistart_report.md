# 成交金额加权收益率与等权收益率差值的增量反证（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期内以成交金额加权的平均日收盘收益率减去同期等权平均日收盘收益率（衡量资金集中成交日是否集中在上涨日或下跌日），是否相对单纯等权累计收益率具有可检验的增量预测价值？请以等权收益率为反证并评估成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_sum(safe_div(amount, rolling_sum(amount, 20)) * ret(hfq_close, 1), 5) - rolling_mean(ret(hfq_close, 1), 5) - (rolling_sum(safe_div(amount, rolling_sum(amount, 20)) * ret(hfq_close, 1), 20) - rolling_mean(ret(hfq_close, 1), 20)))`
- **反证表达式**：`rank(rolling_sum(ret(hfq_close, 1), 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 39 / 反证 6 / 联合 39 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.34% |
| `bt.beta` | 0.92680 |
| `bt.excess_0x` | -2.26% |
| `bt.excess_1x` | -7.22% |
| `bt.excess_2x` | -11.93% |
| `bt.ir` | -0.71670 |
| `bt.sharpe` | 0.06020 |
| `bt.turnover` | 20.01670 |
| `challenge.causal_high_vol_ic` | -0.06856 |
| `challenge.causal_low_vol_ic` | 0.00043 |
| `challenge.corr_log_float_mv` | 0.08090 |
| `challenge.corr_low_turn60` | 0.02470 |
| `challenge.corr_mom_230_20` | 0.01280 |
| `challenge.corr_ret5` | 0.99940 |
| `challenge.corr_rolling_beta60` | -0.01060 |
| `challenge.corr_vol10` | 0.06550 |
| `challenge.coverage` | 0.99590 |
| `challenge.daily_rank_autocorr` | 0.75620 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.44000 |
| `challenge.mean_ic` | -0.01660 |
| `challenge.nw_t10` | -1.42000 |
| `main.causal_high_vol_ic` | 0.06062 |
| `main.causal_low_vol_ic` | 0.01534 |
| `main.corr_log_float_mv` | -0.10090 |
| `main.corr_low_turn60` | 0.12760 |
| `main.corr_mom_230_20` | 0.01310 |
| `main.corr_ret5` | -0.75760 |
| `main.corr_rolling_beta60` | -0.12470 |
| `main.corr_vol10` | -0.26460 |
| `main.coverage` | 0.99590 |
| `main.daily_rank_autocorr` | 0.83820 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.23800 |
| `main.full_ic` | -0.00114 |
| `main.implied_turnover` | 18.98000 |
| `main.mean_ic` | 0.02652 |
| `main.nw_t10` | 2.61470 |
| `main.partial_ic` | 0.02032 |
| `main.partial_t` | 3.04600 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）成交金额加权收益相对等权收益的短长窗口差值（集中度加速度）在动态中证500成分股中，若资金集中于上涨日则预示未来5日收益更高，若集中于下跌日则相反；该信号应相对单纯等权累计收益具有增量预测力。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：动态中证500成分股，样本外评估窗口2023-01-09至2025-12-23，5日预测期 · 边界限制：该假设的增量预测部分未获完整控制与成本检验支持，见后续论断。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正且NW t(10)超过2，分期方向均为正；在加入部分控制变量后残差IC仍为正且t值超过2。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：全样本与两个子区间（2023-2024、2025） · 边界限制：上述结论仅针对主项原始信号与部分控制残差，不涉及完整控制残差与成本后表现。
- **[c3]**（置信度：`high`）在完整控制变量集下，主项残差IC转为负值且NW t(10)为负，未达到正显著性门槛。
  - 依据：`main.full_ic`、`main.full_ctrl_t10` · 适用范围：完整控制残差检验 · 边界限制：残差IC为负且不显著，说明主项信号在控制等权收益等变量后缺乏稳定增量信息。
- **[c4]**（置信度：`high`）回测中主项在0x、1x与2x交易成本下的超额收益均为负，换手率处于较高水平，信息比率与夏普比率为负或接近零。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：76次调仓、样本外回测边界内 · 边界限制：高换手与负超额表明信号在扣除交易成本后不具备可交易性。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（单纯等权累计收益）与主项高度相关，且其自身平均秩相关为负、NW t(10)为负；在反证语义下观察到的增量方向为负且不显著，提示主项的正向表现可能部分来自与等权收益共同暴露的动量/反转成分，而非独立的资金集中度信息。
  - 依据：`main.corr_ret5`、`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5` · 适用范围：反证语义为incremental、期望方向为正的对照检验 · 边界限制：反证语义裁决为unknown，不能据此断言主项完全由等权收益驱动，仅说明增量证据不足。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects：完整控制残差未通过、1x与2x成本下超额未通过、历史第7项对照参考未通过；因此不能声称全部门禁通过，主项仅通过部分门禁。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0统一协议门禁结果 · 边界限制：结论受限于当前样本窗口与成本假设，换手与容量约束可能进一步削弱实际表现。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）建议在更长样本与不同成分股池上，以等权收益为基准做正交化后重新检验集中度加速度的增量IC，并采用换手惩罚与容量约束评估净超额。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.turnover`、`challenge.mean_ic` · 适用范围：后续研究设计 · 边界限制：需避免样本内选择偏差，并预先固定控制变量集与成本参数。
