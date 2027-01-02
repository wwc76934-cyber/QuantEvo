# 高换手滞涨摩擦（单位绝对收益所消耗的换手率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期累计换手率与绝对价格变动幅度之比（衡量单位价格波动消耗了多少筹码换手，识别高换手滞涨派发 vs 低换手轻松推动），在控制静态换手率与波动率暴露后，是否对未来五日超额收益具有独立预测价值？请设计竞争反证并严格检验费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-spearman_corr(rolling_sum(turn, 120), ret(hfq_close, 120), 120))`
- **反证表达式**：`neutral(-safe_div(spearman_corr(rolling_sum(turn, 120), ret(hfq_close, 120), 120), emax(rolling_std(ret(hfq_close, 60), 60), 0.01)))`
- **回看窗口 / 最小截面 / 成员口径**：主 240 / 反证 240 / 联合 240 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.55% |
| `bt.beta` | 0.88310 |
| `bt.excess_0x` | -5.50% |
| `bt.excess_1x` | -7.03% |
| `bt.excess_2x` | -8.53% |
| `bt.ir` | -0.88130 |
| `bt.sharpe` | 0.07540 |
| `bt.turnover` | 6.27090 |
| `challenge.causal_high_vol_ic` | -0.00131 |
| `challenge.causal_low_vol_ic` | 0.00210 |
| `challenge.corr_log_float_mv` | -0.00870 |
| `challenge.corr_low_turn60` | -0.00990 |
| `challenge.corr_mom_230_20` | -0.04850 |
| `challenge.corr_ret5` | 0.00160 |
| `challenge.corr_rolling_beta60` | 0.01340 |
| `challenge.corr_vol10` | 0.04140 |
| `challenge.coverage` | 0.97360 |
| `challenge.daily_rank_autocorr` | 0.99850 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.35000 |
| `challenge.mean_ic` | 0.00126 |
| `challenge.nw_t10` | 0.29030 |
| `main.causal_high_vol_ic` | -0.00670 |
| `main.causal_low_vol_ic` | 0.01240 |
| `main.corr_log_float_mv` | -0.07730 |
| `main.corr_low_turn60` | 0.12720 |
| `main.corr_mom_230_20` | -0.16280 |
| `main.corr_ret5` | 0.00610 |
| `main.corr_rolling_beta60` | -0.07560 |
| `main.corr_vol10` | -0.09310 |
| `main.coverage` | 0.97360 |
| `main.daily_rank_autocorr` | 0.99920 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.32000 |
| `main.full_ic` | 0.00537 |
| `main.implied_turnover` | 1.54000 |
| `main.mean_ic` | 0.00769 |
| `main.nw_t10` | 0.92320 |
| `main.partial_ic` | 0.00964 |
| `main.partial_t` | 2.31500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）中期（120 日）累计换手与价格推进的秩相关越低，代表筹码大量换手却未形成价格单调推进（派发/滞涨），未来 5 日超额收益越低；反之换手与价格推进高度一致（低换手轻松推动）则未来收益更高，且该关系在控制静态换手率与波动率暴露后仍具独立预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09 至 2025-12-23 密封留出样本，5 日预测窗口 · 边界限制：该假设的独立预测力在完整控制后未获统计支持，仅部分控制下显著，属待进一步验证的机制假设。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正值但幅度有限，NW t(10) 未达到常规显著性门槛；分期看 2023-2024 与 2025 两段方向均为正，但两段 t 值均不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号在全样本与两个子期的秩相关表现 · 边界限制：主项 IC 幅度与 t 值均未通过预设门禁，不能据此宣称存在稳健的独立预测力。
- **[c3]**（置信度：`high`）在部分控制（静态换手率）下残差 IC 为正且 t 值达到显著水平；但在完整控制（静态换手率与波动率暴露）下残差 IC 虽仍为正，t 值明显回落且未达显著门槛，说明独立预测力对波动率暴露的控制高度敏感。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：部分控制与完整控制残差 IC 的对比 · 边界限制：完整控制下显著性消失，无法排除信号主要由波动率相关暴露驱动。
- **[c4]**（置信度：`high`）费后表现全面为负：零成本、1x 与 2x 交易成本下的超额收益均为负，IR 为负，且组合换手负担较高，成本上升进一步放大负超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.turnover`、`main.implied_turnover` · 适用范围：回测组合在 0x/1x/2x 成本下的费后超额与换手 · 边界限制：零成本下超额已为负，说明负超额并非仅由交易成本造成，信号本身的多空方向或组合构建存在问题。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（以波动率标准化的换手-价格相关构造）的增量检验语义为 unknown：其平均 IC 与 NW t 值均接近零且不显著，两子期方向不一致（一段为负、一段为正），未能提供独立于主项的增量信息，因此不能作为支持主项机制的有效反证。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`challenge.corr_vol10` · 适用范围：反证构造的增量语义与相关性结构 · 边界限制：反证语义判定为 unknown，既不能确认也不能否定主项机制，需结合其他对照进一步区分。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与低换手率暴露呈正相关，与波动率暴露呈负相关，与中期动量呈负相关，表明信号与常见风格因子存在不可忽略的共线性；完整控制后显著性消失，提示观测到的部分预测力可能部分来自这些风格暴露而非独立信息。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_mom_230_20`、`main.corr_log_float_mv` · 适用范围：主项信号与风格/流动性暴露的相关结构 · 边界限制：相关性为全样本统计，未刻画时变暴露；共线性诊断不足以完全排除残余独立信息。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更严格的波动率中性化与行业中性化框架下重估该信号，并检验不同回看窗口（如 60/120/240 日）与不同预测窗口的稳健性，同时以换手率调整后的净 IC 作为核心评价指标。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.turnover` · 适用范围：信号改进与稳健性检验方向 · 边界限制：属研究设计建议，尚未执行，不构成对当前结论的支持。
