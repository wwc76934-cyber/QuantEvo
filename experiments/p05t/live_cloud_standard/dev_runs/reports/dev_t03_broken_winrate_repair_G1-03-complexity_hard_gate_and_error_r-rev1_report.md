# 修复正收益天数占比的错误公式实现（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，历史实验误用 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20` 衡量正收益天数占比（实际计算的是截断涨幅均值而非 I(ret>0) 胜率）。请修复为严格的正收益天数占比指标，并检验其在控制风格与交易成本后的独立价值。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(where(ret(hfq_close, 1) > 0, 1, 0), 60))`
- **反证表达式**：`neutral(rolling_mean(where(ret(hfq_close, 1) > 0, 1, 0), 120))`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 121 / 联合 121 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.85% |
| `bt.beta` | 1.00670 |
| `bt.excess_0x` | 1.23% |
| `bt.excess_1x` | -1.71% |
| `bt.excess_2x` | -4.57% |
| `bt.ir` | -0.18000 |
| `bt.sharpe` | 0.08190 |
| `bt.turnover` | 9.89520 |
| `challenge.causal_high_vol_ic` | -0.02005 |
| `challenge.causal_low_vol_ic` | 0.00139 |
| `challenge.corr_log_float_mv` | 0.23300 |
| `challenge.corr_low_turn60` | -0.13670 |
| `challenge.corr_mom_230_20` | 0.35740 |
| `challenge.corr_ret5` | 0.08650 |
| `challenge.corr_rolling_beta60` | 0.08330 |
| `challenge.corr_vol10` | 0.17890 |
| `challenge.coverage` | 0.99960 |
| `challenge.daily_rank_autocorr` | 0.99130 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 1.85000 |
| `challenge.mean_ic` | -0.00307 |
| `challenge.nw_t10` | -0.37140 |
| `main.causal_high_vol_ic` | -0.01685 |
| `main.causal_low_vol_ic` | -0.01112 |
| `main.corr_log_float_mv` | 0.18000 |
| `main.corr_low_turn60` | -0.11110 |
| `main.corr_mom_230_20` | 0.24950 |
| `main.corr_ret5` | 0.12510 |
| `main.corr_rolling_beta60` | 0.05740 |
| `main.corr_vol10` | 0.18080 |
| `main.coverage` | 0.99960 |
| `main.daily_rank_autocorr` | 0.98040 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -0.13000 |
| `main.full_ic` | -0.00070 |
| `main.implied_turnover` | 4.13000 |
| `main.mean_ic` | -0.01231 |
| `main.nw_t10` | -1.63620 |
| `main.partial_ic` | -0.00904 |
| `main.partial_t` | -1.59500 |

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

- **[c1]**（置信度：`low`）严格0/1正收益天数占比在60日窗口下是低换手、低波动的稳定性代理；其原始横截面排名主要被低换手风格吸收，先做行业中性化剥离行业与低换手共同暴露后，剩余部分才可能反映个股自身收益路径的持续性，从而在控制风格后保留独立信息并进一步压降换手。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，60日窗口，验证期2020-01-16至2022-12-21 · 边界限制：该假设在本次验证中未获支持：主项IC为负且不显著，完整控制残差IC接近零且t为负，换手未压降。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60日严格正收益天数占比，行业中性化）在验证期平均秩相关为负且不显著，NW t(10)未达正向显著性门槛；两个子期方向均为负。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：动态中证500成分股，验证期2020-01-16至2022-12-21，711个交易日 · 边界限制：仅反映验证期样本；未覆盖更早或更晚时段。
- **[c3]**（置信度：`high`）在部分控制与完整风格控制后，主项残差IC仍为负且不显著，完整控制残差t值为负；控制风格后未观察到正向独立信息。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：验证期，主项60日窗口 · 边界限制：控制变量集合以可用引用为准；残差IC接近零，统计功效有限。
- **[c4]**（置信度：`high`）主项在1x与2x交易成本下超额均为负，换手水平较高；0x成本下超额为正但幅度有限，成本后收益被换手侵蚀。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：验证期回测，76次调仓，purge_gap已遵守 · 边界限制：回测边界截至2022-12-30；成本假设为1x/2x线性成本。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项与低换手、波动、动量等风格存在横截面相关，其原始排名可能主要反映风格暴露而非个股收益路径持续性；行业中性化后残差信息未转化为正向独立IC，且反证对照（120日窗口）平均IC为负、t为负，语义裁决为unknown，不支持稳健性方向。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_mom_230_20`、`challenge.mean_ic`、`challenge.nw_t10`、`main.causal_low_vol_ic`、`main.causal_high_vol_ic` · 适用范围：验证期，主项与120日反证对照 · 边界限制：相关性为横截面秩相关，不能直接等同于因果吸收；反证语义裁决为unknown，不能据此断言机制被证伪。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为rejects，历史七项门禁均未通过；主项与反证项在验证期均未呈现正向显著IC，且换手与成本后超额为负，因此不能声称该指标在控制风格与成本后具有独立价值。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：验证期整体裁决 · 边界限制：裁决基于当前样本与成本设定；不排除其他窗口、其他市场状态或非线性构造下存在不同结果。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同市场状态下，检验严格正收益天数占比与换手、波动、动量的条件交互，并测试更短或更长窗口及非线性变换，以判断是否存在条件性独立信息。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_mom_230_20`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：未来扩展检验 · 边界限制：仅为研究建议，未在本次验证中执行。
