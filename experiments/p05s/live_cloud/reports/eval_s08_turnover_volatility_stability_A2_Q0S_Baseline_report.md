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

- **[c1]**（置信度：`medium`）在中证500动态成分股中，中期换手率变异系数（rolling_std(turn,60)/rolling_mean(turn,60)）越低，代表交易活跃度越平稳、缺乏脉冲式游资炒作，未来五日收益越高；该二阶稳定性在剥离静态低换手水平（low_turn60）与市值后仍具独立预测力，且优于单纯低换手均值的一阶解释。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic` · 适用范围：中证500动态成分股，60日滚动窗口，未来五日收益预测 · 边界限制：该假设的独立预测力仅在统计层面得到部分支持，真实成本下的可交易性未获验证。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项换手率变异系数在样本期内平均秩相关为正且NW t(10)显著为正；在部分控制与完整控制（含low_turn60与市值）后，残差IC仍为正且t值显著为正，说明其预测力在统计上未被静态低换手与市值完全吸收。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：sealed_holdout 2023-01-09至2025-12-23，717个交易日 · 边界限制：统计显著性不等于经济显著性；完整控制残差IC幅度明显小于原始IC，独立增量有限。
- **[c3]**（置信度：`high`）主项在零成本、1x与2x交易成本下的超额收益均为负，且随成本上升进一步恶化；组合换手负担很高，隐含换手远高于竞争对照，表明该信号在真实成本下不具备可交易性，程序化裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir` · 适用范围：回测区间76次调仓，含成本敏感性 · 边界限制：负超额可能部分源于组合构建与基准选择，但成本敏感性方向明确。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）静态低换手均值（low_turn60）作为竞争对照，其平均秩相关与NW t值均高于主项，且反证语义判定为aligned（方向一致、显著为正）；主项与low_turn60存在正相关，提示主项的部分预测力可能与静态低换手水平共享信息，而非纯粹的二阶稳定性。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`main.corr_low_turn60` · 适用范围：竞争对照检验，反证语义独立于历史7门禁 · 边界限制：竞争对照在2025子期方向转负，其优势并非全期稳定；相关性为正说明两者同向而非完全替代。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项换手率变异系数与波动率、滚动beta等风险特征存在负相关，且日度秩自相关较高，信号可能部分承载低波动/低beta暴露；同时竞争对照在2025子期IC转负，说明低换手类信号的稳定性存在时变风险。
  - 依据：`main.corr_vol10`、`main.corr_rolling_beta60`、`main.daily_rank_autocorr`、`challenge.corr_vol10`、`challenge.corr_rolling_beta60` · 适用范围：风险暴露与稳定性诊断 · 边界限制：未做行业与风格中性化的完整归因，相关性仅反映线性关联。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应在行业与风格中性化框架下，检验换手率变异系数相对low_turn60的增量信息，并采用换手惩罚或持有期延长等降换手设计，重新评估其在1x/2x成本下的净超额。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续研究设计建议 · 边界限制：属于研究建议，尚未执行。
