# 换手率自身的波动率与变异系数（筹码交易稳定性）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期换手率的标准差与均值之比（换手率变异系数，衡量交易活跃度是否平稳而非脉冲式游资炒作），在剥离静态低换手因子（low_turn60）与市值后，是否对未来五日收益具有独立可交易预测价值？请设计静态换手均值作为竞争对照并检验真实成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-safe_div(rolling_std(turn, 60), rolling_mean(turn, 60)))`
- **反证表达式**：`rank(-rolling_mean(turn, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.19% |
| `bt.beta` | 0.86310 |
| `bt.excess_0x` | -0.22% |
| `bt.excess_1x` | -2.79% |
| `bt.excess_2x` | -5.29% |
| `bt.ir` | -0.40550 |
| `bt.sharpe` | 0.31190 |
| `bt.turnover` | 10.09550 |
| `challenge.causal_high_vol_ic` | -0.02280 |
| `challenge.causal_low_vol_ic` | 0.06633 |
| `challenge.corr_log_float_mv` | 0.07820 |
| `challenge.corr_low_turn60` | 1.00000 |
| `challenge.corr_mom_230_20` | -0.09380 |
| `challenge.corr_ret5` | 0.03290 |
| `challenge.corr_rolling_beta60` | -0.52220 |
| `challenge.corr_vol10` | -0.48700 |
| `challenge.coverage` | 0.99370 |
| `challenge.daily_rank_autocorr` | 0.99970 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 0.34000 |
| `challenge.mean_ic` | 0.04432 |
| `challenge.nw_t10` | 2.48540 |
| `main.causal_high_vol_ic` | 0.01932 |
| `main.causal_low_vol_ic` | 0.02495 |
| `main.corr_log_float_mv` | 0.03250 |
| `main.corr_low_turn60` | 0.23960 |
| `main.corr_mom_230_20` | 0.02970 |
| `main.corr_ret5` | -0.02170 |
| `main.corr_rolling_beta60` | -0.15750 |
| `main.corr_vol10` | -0.17630 |
| `main.coverage` | 0.99370 |
| `main.daily_rank_autocorr` | 0.98780 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.10200 |
| `main.full_ic` | 0.00999 |
| `main.implied_turnover` | 4.93000 |
| `main.mean_ic` | 0.02356 |
| `main.nw_t10` | 2.60260 |
| `main.partial_ic` | 0.02106 |
| `main.partial_t` | 4.52100 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在中证500动态成分股中，中期换手率变异系数越低（交易活跃度越平稳、缺乏脉冲式游资炒作），未来五日收益越高；该二阶稳定性在剥离静态低换手水平与市值后仍具独立预测力，并优于单纯低换手均值的一阶解释。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`challenge.mean_ic` · 适用范围：中证500动态成分股，60日滚动窗口，未来五日收益预测 · 边界限制：假设的'优于一阶解释'部分未被证据支持：静态低换手对照的IC与显著性均高于主项，且主项在真实成本下超额为负。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项换手率变异系数在样本期内平均秩相关为正且NW t(10)超过2，分期方向一致为正；部分控制残差IC为正且t值显著，完整控制残差IC为正且t(10)略高于2，说明剥离静态低换手与市值后仍保留一定增量信息。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：2023-01-09至2025-12-23 sealed_holdout，717个交易日 · 边界限制：完整控制残差IC的t值仅略高于阈值，增量信息幅度有限；主项与静态低换手因子存在正相关，二者信息有重叠。
- **[c3]**（置信度：`high`）主项策略在零成本下超额为负，在1x与2x交易成本下超额进一步为负，信息比率与夏普为负或偏低，换手率负担高，隐含换手远高于静态低换手对照；因此真实成本下不具备可交易性，程序化裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：76次再平衡，2023-01-16至2025-12-22执行窗口 · 边界限制：零成本超额已为负，成本并非唯一拖累；回测边界与purge gap已满足，但结论仅限该样本与成本假设。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）静态低换手均值对照（rank(-rolling_mean(turn,60))）的平均秩相关与NW t(10)均高于主项，反证语义判定为aligned且方向为正；这提示主项预测力可能与一阶低换手水平存在信息重叠，但残差比较无法确定各驱动因素的唯一因果归属或贡献份额，主项与静态低换手因子的正相关仅与该竞争解释方向一致。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`main.corr_low_turn60`、`challenge.implied_turnover` · 适用范围：同一60日窗口与样本期的竞争对照 · 边界限制：对照在2025子期IC转负，稳定性弱于主项；反证语义仅用于竞争比较，不替代主项门禁裁决，亦不能据此量化一阶与二阶成分的相对贡献。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与低换手、低波动、低beta等风格因子存在相关，且日度秩自相关高、隐含换手高，说明信号变化缓慢但组合换手成本沉重；此外主项在2025子期t值低于2，分期显著性不稳定。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.daily_rank_autocorr`、`main.implied_turnover` · 适用范围：因子相关结构与子期稳健性 · 边界限制：相关为秩相关，不能直接推断因果；子期划分仅两段，统计功效有限。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在控制静态低换手与市值的横截面上，检验换手率变异系数的增量IC是否在扣除换手成本后仍为正，并测试更长窗口或平滑化处理以降低换手负担。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.turnover` · 适用范围：因子改进与成本后检验 · 边界限制：需新的样本外窗口与更细的成本模型，当前证据不足以支持可交易结论。
