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

- **[c1]**（置信度：`medium`）在中证500动态成分股中，中期换手率变异系数（rolling_std(turn,60)/rolling_mean(turn,60)）越低，交易活跃度越平稳，未来五日收益越高；该二阶稳定性在控制静态低换手水平（low_turn60）与市值后仍具独立预测力，且优于单纯低换手均值的一阶解释。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic` · 适用范围：中证500动态成分股，60日滚动窗口，未来5日收益预测，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设的独立增量预测力仅在统计残差层面得到支持，尚未在扣除真实交易成本后转化为可交易超额收益。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（低换手率变异系数）平均秩相关为正且NW t(10)高于常规阈值，分期方向一致为正；在部分控制与完整控制（low_turn60与市值）后残差IC仍为正且t值显著，说明其预测力在统计上未被静态低换手与市值完全吸收。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在全样本与分期子样本的秩相关检验 · 边界限制：残差IC的绝对水平较小，且统计显著性不等于经济显著性；分期t值低于全样本水平。
- **[c3]**（置信度：`high`）主项策略在零成本、1x与2x交易成本下的超额收益均为负，IR为负，且换手负担显著高于对照项，表明该信号在计入真实成本后不具备可交易性；程序化门禁裁决为rejects，成本项未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：回测边界内（2023-01-13至2025-12-22，76次调仓）的成本后表现 · 边界限制：成本假设为线性比例模型，未考虑冲击成本的非线性与容量约束；换手负担高是超额转负的直接来源之一。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）静态低换手均值对照项（challenge）的平均秩相关为正且NW t(10)显著，反证语义判定为aligned（方向与预期一致），说明一阶低换手水平本身即包含显著的收益预测信息；主项与low_turn60存在正相关，因此主项的增量预测力可能部分反映低换手水平的延续而非独立的二阶稳定性。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：主项与静态低换手对照的竞争性解释比较 · 边界限制：对照项在2025分期方向转负，其稳定性弱于主项；反证语义仅表示竞争方向一致，不构成对主项机制的排他性证明。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与波动率、滚动贝塔等风险因子存在中等程度相关，且日度秩自相关较高、隐含换手远高于对照项，意味着信号变化缓慢但组合调仓频繁；同时主项分期t值低于全样本，2025年对照项方向反转，样本外稳健性存在不确定性。
  - 依据：`main.corr_vol10`、`main.corr_rolling_beta60`、`main.daily_rank_autocorr`、`main.implied_turnover`、`main.days`、`challenge.days` · 适用范围：因子相关结构、换手特征与分期稳健性 · 边界限制：相关性为秩相关，不能直接推断因果；分期样本长度有限，2025年子样本仅237个交易日。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续应检验在降低调仓频率、设置换手缓冲或行业中性化后，主项残差IC能否转化为成本后正超额，并检验其对波动率与贝塔暴露的中性化处理是否改变增量预测力。
  - 依据：`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.corr_vol10`、`main.corr_rolling_beta60` · 适用范围：信号可交易化改造与风险中性化检验 · 边界限制：属于待验证方向，当前证据不支持任何成本后正超额的结论。
