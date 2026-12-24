# 高频条件切换因子的样本内拟合与跨期稳健性诊断（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，用极短窗口（5日）收益率偏离叠加波动状态条件切换构造反转因子，往往在探索期录得较高指标但在跨期发生剧烈衰减。请研究如何通过结构简约化与跨分期一致性诊断，识别高样本外衰减风险并比较简约版本与条件切换版本的跨期稳健性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(safe_div(rolling_std(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 120)) > 1, -1 * ts_rank(ret(hfq_close, 5), 20), -0.5 * ts_rank(ret(hfq_close, 5), 20)))`
- **反证表达式**：`rank(rolling_mean(-1 * ts_rank(ret(hfq_close, 5), 20), 3))`
- **回看窗口 / 最小截面 / 成员口径**：主 121 / 反证 27 / 联合 121 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.20% |
| `bt.beta` | 0.92750 |
| `bt.excess_0x` | 3.28% |
| `bt.excess_1x` | -2.78% |
| `bt.excess_2x` | -8.47% |
| `bt.ir` | -0.32760 |
| `bt.sharpe` | 0.28760 |
| `bt.turnover` | 23.15430 |
| `challenge.causal_high_vol_ic` | 0.04267 |
| `challenge.causal_low_vol_ic` | -0.00774 |
| `challenge.corr_log_float_mv` | -0.01210 |
| `challenge.corr_low_turn60` | -0.00460 |
| `challenge.corr_mom_230_20` | 0.00400 |
| `challenge.corr_ret5` | -0.72660 |
| `challenge.corr_rolling_beta60` | -0.01100 |
| `challenge.corr_vol10` | -0.00660 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.88260 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 28.51000 |
| `challenge.mean_ic` | 0.00470 |
| `challenge.nw_t10` | 0.44120 |
| `main.causal_high_vol_ic` | 0.04281 |
| `main.causal_low_vol_ic` | 0.00326 |
| `main.corr_log_float_mv` | -0.02760 |
| `main.corr_low_turn60` | 0.02470 |
| `main.corr_mom_230_20` | -0.00020 |
| `main.corr_ret5` | -0.73380 |
| `main.corr_rolling_beta60` | -0.03330 |
| `main.corr_vol10` | -0.13260 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.70260 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.23900 |
| `main.full_ic` | -0.00104 |
| `main.implied_turnover` | 25.82000 |
| `main.mean_ic` | 0.01302 |
| `main.nw_t10` | 1.52140 |
| `main.partial_ic` | 0.01512 |
| `main.partial_t` | 3.43500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，5日极短窗口收益偏离叠加波动状态条件切换的复杂反转结构，其探索期较高IC可能主要由短期噪声与状态阈值敏感性驱动，跨期稳健性不足；以无条件平滑收盘反转作为简约对照，若复杂版本在全控制残差IC与交易成本拖累上不能稳定优于简约版本，则应优先保留简约反转结构。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：动态中证500成分股，5日反转与波动状态条件切换结构，跨期稳健性比较 · 边界限制：该假设为研究设计层面的先验判断，需以主项与简约对照的跨期统计及成本后表现共同检验，不能仅凭单一指标确认。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项条件切换反转结构在评估窗口内录得正的平均秩相关，但其NW t统计量未达到常规显著性门槛；分期看，2023-2024子期平均秩相关接近零且不显著，2025子期明显抬升并显著，显示跨分期一致性不足。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项条件切换反转结构，评估窗口2023-01-09至2025-12-23 · 边界限制：分期结果仅反映两个子期，不能外推至更长历史或不同市场状态；NW t统计量基于自相关调整，未覆盖所有多重检验风险。
- **[c3]**（置信度：`high`）主项在部分控制下残差IC为正且t统计量显著，但在完整控制下残差IC转为负值且t统计量不显著，说明其增量信息在纳入完整控制变量后未能保持。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项条件切换反转结构，完整控制残差检验 · 边界限制：完整控制集的具体构成与共线性影响未在证据中展开，残差IC转负可能反映控制变量吸收了信号，也可能反映估计噪声。
- **[c4]**（置信度：`high`）主项在0x成本下录得正超额，但在1x与2x交易成本下超额均为负；其换手水平较高，成本拖累足以抵消毛超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir` · 适用范围：主项条件切换反转结构，交易成本敏感性 · 边界限制：成本假设为线性倍率外推，未考虑冲击成本非线性与容量约束；换手为组合层面统计，未区分成分股流动性差异。
- **[c5]**（置信度：`high`）简约无条件平滑收盘反转对照的平均秩相关与NW t统计量均低于主项，且其分期平均秩相关在2023-2024子期为负、2025子期为正但不显著；其换手与隐含换手高于主项，日度排名自相关高于主项。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.daily_rank_autocorr`、`challenge.implied_turnover`、`challenge.turnover` · 适用范围：简约无条件平滑反转对照，评估窗口2023-01-09至2025-12-23 · 边界限制：对照版本在平均IC上并未优于主项，因此“简约版本更稳健”的假设不能由本证据直接支持；对照的换手更高，成本后表现需结合成本超额判断。

### 竞争解释与反证分析

- **[c6]**（置信度：`medium`）主项在探索期较高IC可能来自波动状态条件切换对短期噪声的放大，而非稳定的反转溢价；反证语义显示独立对照的平均秩相关接近零且不显著，语义裁决为unknown，不能作为主项稳健性的正向确认。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10` · 适用范围：主项条件切换机制与反证对照语义 · 边界限制：反证语义裁决为unknown，既不能确认也不能排除条件切换机制；高波动与低波动条件IC差异仅为主项内部描述，未构成因果识别。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）程序化门禁裁决为rejects，主项在NW t统计量、完整控制残差IC、1x与2x成本超额以及历史第7项对照参考上未通过；因此不能声称主项全部通过或具备跨期稳健性。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：主项条件切换反转结构的门禁裁决 · 边界限制：门禁裁决基于预设阈值与历史7项参考，阈值选择本身可能影响结论；历史第7项为legacy_only参考，不替代反证语义。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）后续应在更长的跨期样本与不同波动状态定义下，比较条件切换版本与简约平滑反转版本的全控制残差IC、分期方向一致性及1x/2x成本后超额，并检验阈值扰动下的衰减敏感性。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：跨期稳健性与结构简约化的后续验证设计 · 边界限制：未来测试需预先固定阈值与分期方案，避免事后选择；动态成分股样本的生存偏差与成分调整效应需单独控制。
