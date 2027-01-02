# 长上影线抛压假说 vs 无方向总振幅竞争解释（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期平均上影线占比（(high - emax(open, close)) / (high - low)）是否真正反映上方套牢盘抛压，还是仅仅等价于无方向高波动效应？请必须构造对称下影线占比或无方向振幅作为竞争反证并给出清晰判别。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 60) - rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 60))`
- **反证表达式**：`rank(rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 17.08% |
| `bt.beta` | 1.28770 |
| `bt.excess_0x` | 9.57% |
| `bt.excess_1x` | 7.18% |
| `bt.excess_2x` | 4.85% |
| `bt.ir` | 0.82340 |
| `bt.sharpe` | 0.59060 |
| `bt.turnover` | 8.46390 |
| `challenge.causal_high_vol_ic` | -0.00272 |
| `challenge.causal_low_vol_ic` | -0.08544 |
| `challenge.corr_log_float_mv` | 0.07840 |
| `challenge.corr_low_turn60` | -0.62640 |
| `challenge.corr_mom_230_20` | 0.18050 |
| `challenge.corr_ret5` | -0.04810 |
| `challenge.corr_rolling_beta60` | 0.54430 |
| `challenge.corr_vol10` | 0.69590 |
| `challenge.coverage` | 0.98050 |
| `challenge.daily_rank_autocorr` | 0.99920 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 0.48000 |
| `challenge.mean_ic` | -0.06502 |
| `challenge.nw_t10` | -3.26220 |
| `main.causal_high_vol_ic` | 0.00690 |
| `main.causal_low_vol_ic` | -0.01463 |
| `main.corr_log_float_mv` | 0.09710 |
| `main.corr_low_turn60` | -0.36160 |
| `main.corr_mom_230_20` | 0.12470 |
| `main.corr_ret5` | 0.02220 |
| `main.corr_rolling_beta60` | 0.31060 |
| `main.corr_vol10` | 0.28220 |
| `main.coverage` | 0.98050 |
| `main.daily_rank_autocorr` | 0.98930 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.92100 |
| `main.full_ic` | 0.00464 |
| `main.implied_turnover` | 2.60000 |
| `main.mean_ic` | -0.00931 |
| `main.nw_t10` | -0.75360 |
| `main.partial_ic` | -0.00353 |
| `main.partial_t` | -0.65900 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`high`）若中期上影线占比真正刻画上方套牢盘抛压，则上影相对下影的净不对称应比单边上影线占比、也比无方向振幅更能预测未来5日收益；若该差分在控制无方向振幅后残差IC归零，则套牢盘解释被证伪。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，60日滚动窗口，未来5日收益预测，2023-01-09至2025-12-23样本外窗口 · 边界限制：该假设的判别依赖残差IC与竞争反证的方向一致性；若主项与反证均不显著，则无法区分“套牢盘效应弱”与“信号构造噪声大”。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（上影线占比减下影线占比的60日滚动均值秩）的平均秩相关为负且绝对值低于主项IC门禁阈值，NW t(10)为负且绝对值低于显著性门禁阈值；分期方向均为负，未通过主项IC与显著性门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：全样本717个交易日，动态中证500成分股，60日滚动窗口 · 边界限制：主项IC为负且不显著，不能据此断言存在反向可交易信号；分期样本量在2025年较小。
- **[c3]**（置信度：`high`）在完整控制变量下，主项残差IC为正但数值很小，NW t(10)低于显著性门禁阈值；部分控制残差IC为负且t值不显著，均未通过残差显著性门禁。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：控制变量包括规模、低换手、动量、短期收益、滚动beta与波动率等 · 边界限制：残差IC符号在部分控制与完整控制间不一致，且均不显著，不能支持套牢盘净不对称的增量预测力。
- **[c4]**（置信度：`high`）主项策略在0x、1x与2x交易成本下超额收益均为正，但换手率较高；程序化门禁裁决为rejects，不能声称全部门禁通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：76次调仓，2023-01-16至2025-12-22执行区间 · 边界限制：成本后超额为正仅反映回测路径，不能替代IC与残差门禁；高换手对成本假设敏感。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）无方向振幅竞争反证（60日高低振幅/收盘价秩）的平均秩相关为负且NW t(10)显著为负，反证语义裁决为opposed；该反证方向与预期正号相反，说明无方向高波动代理并未呈现与套牢盘假设一致的正向预测，但也不能据此排除高波动/低换手等共同暴露对主项的解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`main.corr_vol10`、`main.corr_low_turn60` · 适用范围：同一动态中证500成分股样本与60日窗口 · 边界限制：反证语义为opposed，仅说明方向不符；主项与波动率、低换手存在中等相关，竞争解释未被完全排除。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与无方向振幅、低换手、滚动beta等存在相关暴露，且主项日度秩自相关较高、隐含换手与回测换手存在差异；这些因素限制了将主项收益归因于套牢盘抛压的因果解释。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_rolling_beta60`、`main.daily_rank_autocorr`、`main.implied_turnover`、`bt.turnover` · 适用范围：全样本相关性与换手诊断 · 边界限制：相关性不等于因果；未做正交化后的独立因子检验。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应在控制无方向振幅与低换手后，检验上影减下影净不对称的残差IC是否稳定为正，并比较单边上影、对称下影与振幅的增量解释力，以区分套牢盘机制与高波动代理。
  - 依据：`main.full_ic`、`main.partial_ic`、`challenge.mean_ic`、`main.corr_vol10` · 适用范围：动态中证500成分股，未来5日收益，样本外滚动检验 · 边界限制：需要更长的样本外窗口与多重检验校正，避免数据挖掘。
