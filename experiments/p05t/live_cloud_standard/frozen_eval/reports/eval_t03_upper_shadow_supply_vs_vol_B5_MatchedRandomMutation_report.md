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

- **[c1]**（置信度：`high`）若上影线占比真正刻画上方套牢盘抛压，则其与对称下影线占比之差应对未来5日收益具有正向预测力，且该预测力应显著强于无方向振幅这一纯波动代理；若控制振幅后残差IC归零，则原信号只是无方向高波动效应。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，60日滚动窗口，未来5日收益预测，2023-01-09至2025-12-23 sealed_holdout · 边界限制：该论断为待检验的研究假设，其成立与否取决于后续实证结果；本样本中主项与反证项均未提供支持性证据。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（上影线占比减下影线占比的60日滚动秩）的平均秩相关为负且不显著，NW t(10)为负且绝对值小于2；分期内2023-2024与2025两个子区间方向均为负，未出现方向一致为正的情形。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与分期IC统计，717个交易日 · 边界限制：仅反映秩相关方向与显著性，不直接刻画经济幅度；分期样本长度不等。
- **[c3]**（置信度：`high`）在部分控制与完整控制条件下，主项残差IC均未达到正向显著门槛：部分控制残差IC为负且t值绝对值小于2，完整控制残差IC虽为正但t值小于2，均未满足残差IC>0且t>=2的判别标准。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：控制低换手、动量、波动、滚动beta等协变量后的残差IC检验 · 边界限制：控制变量集合固定，未穷尽所有潜在混杂因子；残差IC符号在部分控制与完整控制间不一致。
- **[c4]**（置信度：`high`）回测层面，主项在0x、1x与2x交易成本下的超额收益均为正，但换手率处于较高水平，隐含换手亦高于反证项；超额为正与IC检验未通过并存，说明成本后超额不能替代预测力显著性证据。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：76次调仓、2023-01-16至2025-12-22执行区间的组合回测 · 边界限制：超额为正可能受市场beta与风格暴露影响（beta大于1），不构成信号有效性的充分证据。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）无方向振幅反证项的平均秩相关为负且NW t(10)显著为负，语义裁决为与预期方向相反；同时反证项与10日波动、滚动beta、低换手等变量高度相关，表明高波动/低换手风格本身对未来收益呈负向关系，主项与反证项共享的波动成分更可能解释二者共有的负向表现，而非上方套牢盘抛压机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_rolling_beta60`、`challenge.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60` · 适用范围：反证项与主项的相关结构及反证语义裁决 · 边界限制：相关性为横截面秩相关，不能确立因果；反证语义裁决独立于历史七门参考，二者不可混用。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为rejects，历史七门中仅成本后超额一项通过，主项IC、显著性、分期方向一致性与残差IC门槛均未通过；因此不能声称该信号通过全部检验，也不能据此断言套牢盘抛压机制成立或唯一。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0统一协议下的门禁裁决 · 边界限制：裁决基于单一sealed_holdout窗口与固定参数，未覆盖参数敏感性与其他市场状态。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长样本与不同波动分层下，检验上影线占比与下影线占比之差的增量信息是否在控制振幅与换手后仍稳定存在，并采用正交化或分层中性化设计区分套牢盘抛压与无方向高波动效应。
  - 依据：`main.full_ic`、`main.partial_ic`、`challenge.mean_ic`、`main.corr_vol10` · 适用范围：信号机制判别的方法学改进方向 · 边界限制：属于研究设计建议，尚未执行，不构成当前证据。
