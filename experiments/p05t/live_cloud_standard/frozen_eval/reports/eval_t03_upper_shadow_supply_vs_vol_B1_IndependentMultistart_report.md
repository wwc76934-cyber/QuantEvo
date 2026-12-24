# 长上影线抛压假说 vs 无方向总振幅竞争解释（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期平均上影线占比（(high - emax(open, close)) / (high - low)）是否真正反映上方套牢盘抛压，还是仅仅等价于无方向高波动效应？请必须构造对称下影线占比或无方向振幅作为竞争反证并给出清晰判别。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 20) - rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20)))`
- **反证表达式**：`rank(-rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.47% |
| `bt.beta` | 0.74950 |
| `bt.excess_0x` | -3.45% |
| `bt.excess_1x` | -7.10% |
| `bt.excess_2x` | -10.62% |
| `bt.ir` | -0.77420 |
| `bt.sharpe` | 0.08030 |
| `bt.turnover` | 14.84600 |
| `challenge.causal_high_vol_ic` | -0.01120 |
| `challenge.causal_low_vol_ic` | -0.02342 |
| `challenge.corr_log_float_mv` | 0.01690 |
| `challenge.corr_low_turn60` | -0.29590 |
| `challenge.corr_mom_230_20` | -0.00550 |
| `challenge.corr_ret5` | 0.03180 |
| `challenge.corr_rolling_beta60` | 0.31550 |
| `challenge.corr_vol10` | 0.34980 |
| `challenge.coverage` | 0.99320 |
| `challenge.daily_rank_autocorr` | 0.95450 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 10.39000 |
| `challenge.mean_ic` | -0.02040 |
| `challenge.nw_t10` | -1.97160 |
| `main.causal_high_vol_ic` | 0.01836 |
| `main.causal_low_vol_ic` | 0.01469 |
| `main.corr_log_float_mv` | -0.08130 |
| `main.corr_low_turn60` | 0.24250 |
| `main.corr_mom_230_20` | -0.07100 |
| `main.corr_ret5` | -0.05830 |
| `main.corr_rolling_beta60` | -0.20870 |
| `main.corr_vol10` | -0.21510 |
| `main.coverage` | 0.99320 |
| `main.daily_rank_autocorr` | 0.95620 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.65000 |
| `main.full_ic` | -0.00249 |
| `main.implied_turnover` | 10.34000 |
| `main.mean_ic` | 0.01559 |
| `main.nw_t10` | 1.70140 |
| `main.partial_ic` | 0.00520 |
| `main.partial_t` | 1.28800 |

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

- **[c1]**（置信度：`medium`）上影线占比若真正刻画上方套牢盘抛压，则其负向预测力应显著强于对称下影线占比，并在控制无方向振幅后仍保留；若仅是无方向高波动效应，则上下影线应呈近似同向负向预测且加入振幅后信号消失。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，20日滚动上影线占比与对称下影线占比的横截面预测比较 · 边界限制：该判别依赖对称下影线与振幅代理的构造质量，且未直接观测套牢盘持仓结构。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项上影线占比信号的平均秩相关为正，但NW t(10)未达到预设阈值；分期看2023-2024区间为正、2025区间明显减弱。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：全样本与分期主项IC统计 · 边界限制：统计显著性不足，不能据此确认稳定预测力。
- **[c3]**（置信度：`high`）在部分控制与完整控制后，主项残差IC均未达到预设的正向显著门槛，完整控制残差IC为负且t值为负；同时1x与2x交易成本下超额均为负，换手水平较高。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：控制残差与成本后回测表现 · 边界限制：控制变量集合与成本假设影响结论外推；程序化裁决为rejects，不能声称全部通过。

### 经济机制解读

- **[c5]**（置信度：`low`）主项与无方向波动代理的相关性为负，而与下影线竞争项的相关性为正，说明上影线占比与波动率代理并非简单同向，但其残差信号在控制后未能保留，套牢盘抛压机制缺乏增量证据。
  - 依据：`main.corr_vol10`、`main.corr_rolling_beta60`、`challenge.corr_vol10`、`challenge.corr_rolling_beta60`、`main.full_ic` · 适用范围：波动率与beta代理的相关结构及控制后残差 · 边界限制：相关性不等于因果，控制后信号消失也可能源于代理变量共线或样本噪声。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）对称下影线占比作为竞争反证给出与主项方向相反的负向平均秩相关，且其NW t(10)接近负向显著；这与“上影线仅等价于无方向高波动效应”的预期不一致，提示主项与下影线并非同向高波动代理。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic` · 适用范围：对称下影线竞争反证的横截面IC比较 · 边界限制：反证语义裁决为unknown，且下影线自身也可能含方向性信息，不能单独据此确认套牢盘机制。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为rejects，主项NW t值、控制残差门槛与成本后超额均未通过，且反证语义裁决为unknown；因此不能声称假设获得验证或全部门禁通过。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.nw_t10` · 适用范围：整体门禁与反证语义裁决 · 边界限制：结论受样本区间、成本假设与控制变量设定约束。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长样本与不同持有期下，构造对称下影线、无方向振幅及换手/波动正交化版本，检验上影线占比是否在剔除振幅后仍具增量预测力，并检验其与套牢盘代理变量的条件关系。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.mean_ic`、`main.corr_vol10` · 适用范围：后续判别性检验设计 · 边界限制：需新增数据与代理变量，当前证据不足以支持该检验结论。
