# Amihud 单位成交额价格冲击的相对变化趋势（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股单位成交金额引发的价格波动幅度（|日收益率|/成交金额，Amihud 非流动性代理）相对自身中长期水平的变化趋势，是否对未来五日超额收益具有独立预测能力？请明确控制规模、换手率与波动率风格，设计有辨别力的反证，并评估真实交易成本下的可实施性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(safe_div(rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 20), rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 60)), 20))`
- **反证表达式**：`rank(rolling_mean(safe_div(rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 20), rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 60)), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 119 / 联合 119 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 11.75% |
| `bt.beta` | 0.97150 |
| `bt.excess_0x` | 5.65% |
| `bt.excess_1x` | 2.31% |
| `bt.excess_2x` | -0.93% |
| `bt.ir` | 0.28240 |
| `bt.sharpe` | 0.51880 |
| `bt.turnover` | 12.41320 |
| `challenge.causal_high_vol_ic` | 0.00678 |
| `challenge.causal_low_vol_ic` | 0.01352 |
| `challenge.corr_log_float_mv` | -0.10710 |
| `challenge.corr_low_turn60` | 0.17550 |
| `challenge.corr_mom_230_20` | -0.17560 |
| `challenge.corr_ret5` | 0.01520 |
| `challenge.corr_rolling_beta60` | 0.03810 |
| `challenge.corr_vol10` | -0.06910 |
| `challenge.coverage` | 0.98680 |
| `challenge.daily_rank_autocorr` | 0.99860 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.70000 |
| `challenge.mean_ic` | 0.01186 |
| `challenge.nw_t10` | 1.03730 |
| `main.causal_high_vol_ic` | 0.02444 |
| `main.causal_low_vol_ic` | 0.01862 |
| `main.corr_log_float_mv` | -0.07690 |
| `main.corr_low_turn60` | 0.07680 |
| `main.corr_mom_230_20` | -0.10000 |
| `main.corr_ret5` | 0.01820 |
| `main.corr_rolling_beta60` | 0.01930 |
| `main.corr_vol10` | -0.05510 |
| `main.coverage` | 0.98680 |
| `main.daily_rank_autocorr` | 0.99640 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.50000 |
| `main.full_ic` | 0.00739 |
| `main.implied_turnover` | 6.65000 |
| `main.mean_ic` | 0.02005 |
| `main.nw_t10` | 2.00450 |
| `main.partial_ic` | 0.01109 |
| `main.partial_t` | 2.26300 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）Amihud 非流动性相对自身中长期水平上升（单位成交金额引发的价格波动放大）对应未来五日超额收益更低；对 20 日平滑趋势做横截面排序可保留负向预测力并降低换手，从而在 1x 成本后仍具可实施性。
  - 依据：`main.mean_ic`、`main.nw_t10`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，20日平滑主项与60日平滑反证项 · 边界限制：方向性假设与可实施性假设需分别检验；主项显著性处于临界水平，且可实施性在成本与换手维度未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且 NW t(10) 达到显著性阈值，分期方向一致为正；但加入完整风格控制后残差 IC 虽为正，其 t 值低于显著性阈值，未通过完整控制残差显著性门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项20日平滑趋势，全样本与分期 · 边界限制：部分控制残差显著而完整控制残差不显著，说明规模、换手、波动率等风格暴露吸收了相当部分预测力；程序化裁决为 rejects，不能声称全部门禁通过。
- **[c3]**（置信度：`high`）主项回测在零成本下超额为正，1x 成本下超额仍为正但明显收窄，2x 成本下超额转为负；换手水平较高，成本负担是主要拖累。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项策略回测，76次调仓，2023-01至2025-12 · 边界限制：2x 成本下超额为负，1x 与 2x 成本下超额均为正的门禁未通过；高换手使净收益对成本假设高度敏感。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（60日平滑趋势）的平均秩相关为正但 NW t(10) 未达显著，反证语义判定为 unknown，未构成对主项负向预测力的显著反向证据；同时主项与低换手、规模、动量等风格存在相关，预测力可能部分来自风格暴露而非独立流动性信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`main.corr_log_float_mv`、`main.corr_mom_230_20`、`main.corr_vol10` · 适用范围：反证项与风格相关性诊断 · 边界限制：反证语义为 unknown，不能据此确认或排除竞争性解释；相关性为横截面秩相关，非因果识别。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项日度秩自相关很高、隐含换手与回测换手均偏高，且 2025 分期 NW t(10) 明显低于 2023-2024，样本外稳定性与成本后可实施性存疑；完整控制残差与成本门禁未通过，整体裁决为 rejects。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`bt.turnover`、`main.coverage`、`main.days` · 适用范围：主项全样本与分期稳定性 · 边界限制：评估窗口仅约三年、76次调仓，分期样本量有限；结论受成本假设与风格控制设定影响。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在更严格的中性化（行业+规模+换手+波动率+动量）与更长样本上检验残差 IC 的稳健性，并测试更长平滑窗口或换手惩罚以降低换手、改善 1x/2x 成本后超额。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_2x`、`bt.turnover`、`challenge.implied_turnover` · 适用范围：后续研究设计建议 · 边界限制：属建议性测试，尚未执行，不能作为当前证据。
