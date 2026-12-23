# 开发集 2：日内收益离散度与偏离常态（源自 P05-Q 主题二 / 案例 B）（P05-R E_R 结构化研究报告）

> **研究问题**：动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交易的独立预测价值？请分析风格重叠、换手与真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-delta(rolling_std(hfq_close / hfq_open - 1, 20), 60))`
- **反证表达式**：`rank(-delta(rolling_std(hfq_close / hfq_open - 1, 20), 40))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 60 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.57% |
| `bt.beta` | 1.03500 |
| `bt.excess_0x` | -0.83% |
| `bt.excess_1x` | -4.27% |
| `bt.excess_2x` | -7.59% |
| `bt.ir` | -0.43560 |
| `bt.sharpe` | 0.19170 |
| `bt.turnover` | 13.64200 |
| `challenge.causal_high_vol_ic` | 0.04074 |
| `challenge.causal_low_vol_ic` | 0.01561 |
| `challenge.corr_log_float_mv` | -0.01480 |
| `challenge.corr_low_turn60` | -0.02140 |
| `challenge.corr_mom_230_20` | 0.04860 |
| `challenge.corr_ret5` | -0.06350 |
| `challenge.corr_rolling_beta60` | 0.00600 |
| `challenge.corr_vol10` | -0.31380 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.95730 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 11.14000 |
| `challenge.mean_ic` | 0.02181 |
| `challenge.nw_t10` | 2.32830 |
| `main.causal_high_vol_ic` | 0.03103 |
| `main.causal_low_vol_ic` | 0.01845 |
| `main.corr_log_float_mv` | -0.02560 |
| `main.corr_low_turn60` | 0.05350 |
| `main.corr_mom_230_20` | 0.02030 |
| `main.corr_ret5` | -0.05640 |
| `main.corr_rolling_beta60` | -0.08070 |
| `main.corr_vol10` | -0.33380 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.96080 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.13600 |
| `main.full_ic` | 0.00567 |
| `main.implied_turnover` | 10.38000 |
| `main.mean_ic` | 0.02156 |
| `main.nw_t10` | 2.26440 |
| `main.partial_ic` | 0.01867 |
| `main.partial_t` | 3.37600 |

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

- **[c1]**（置信度：`medium`）在动态中证500中，个股日内收益离散度相对自身60日基线的差分（当前20日波动率高于基线）取负号后，对未来5日收益具有正向预测价值，且差分形式相比比值形式更少受波动率水平风格主导、换手更低。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.corr_vol10`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：动态中证500全样本，2023-01-09至2025-12-23，日频调仓，5日预测窗口 · 边界限制：该假设为事前设定，需与后续经验事实及门禁裁决区分；差分形式相对比值形式的风格与换手优势在本证据包中仅能通过主项与挑战项对照间接观察。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且NW t(10)超过2，分期方向一致为正；但加入完整控制变量后残差IC虽仍为正，其t值低于2，未达到完整控制残差显著性门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号，sealed_holdout评估窗口，717个交易日 · 边界限制：完整控制残差IC为正但不显著，说明独立于控制变量的增量预测力证据不足；部分控制残差显著为正仅说明在较少控制下仍有信息。
- **[c3]**（置信度：`high`）主项策略在零成本、1倍与2倍交易成本下的超额收益均为负，且换手负担较高（实现换手与隐含换手均处于两位数水平），成本后表现进一步恶化；程序化门禁裁决为rejects，不能声称全部通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项策略回测，76次调仓，2023-01-16至2025-12-22执行窗口 · 边界限制：零成本超额已为负，成本并非唯一拖累；换手高企使成本敏感性放大，但无法据此区分信号失效与组合构建/基准选择的影响。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义检验方向与预期一致且显著为正，表明信号方向并非反向；但主项与波动率水平风格（corr_vol10）存在明显负相关，且与短期收益反转（corr_ret5）负相关，提示预测力可能部分与低波动/反转风格重叠，而非纯粹的日内离散度偏离独立信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`challenge.corr_vol10`、`main.corr_ret5`、`challenge.corr_ret5`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：主项与挑战项对照，反证语义检验与风格相关性 · 边界限制：相关性证据不能确立因果归属；反证语义仅验证方向一致性，不替代完整控制残差与成本门禁；corr_low_turn60在主项为正、挑战项为负，指向两者换手特征不同。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）本证据包中完整控制残差显著性不足、成本后超额为负且换手偏高，程序化裁决为rejects；因此不能将主项IC显著解读为可交易的独立预测价值，也不能声称全部门禁通过。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：整体研究结论边界 · 边界限制：该限制针对当前表达式与参数设定；更换差分窗口、控制变量集合或组合构建方式后结论可能变化，需另行检验。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应检验在更严格的控制变量集合下残差IC是否稳定显著，并评估降低换手的组合构建（如信号平滑、调仓频率调整）能否使成本后超额转正，同时用比值形式与差分形式的对照检验风格重叠差异。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.implied_turnover`、`challenge.implied_turnover`、`main.corr_vol10`、`challenge.corr_vol10` · 适用范围：后续研究设计 · 边界限制：属于待检验方向，当前证据包未提供这些变体的结果。
