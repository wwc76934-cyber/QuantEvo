# 单日成交量变化率脉冲引发的换手成本侵蚀归因（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，基于成交股数变化（volume / rolling_mean(volume, 20) 或 delta(volume, 1)）构造的放量反转信号，请重点归因其在双周 0x 毛超额与 1x/2x 实盘成本之间的收益侵蚀结构，并检验中期平滑能否在保留预测方向的同时将换手率控制在可交易区间。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-rolling_mean(rolling_std(safe_div(volume, rolling_mean(volume, 20)), 20) * (hfq_close / hfq_open - 1), 60))`
- **反证表达式**：`rank(-rolling_mean(rolling_std(safe_div(volume, rolling_mean(volume, 20)), 20) * (hfq_close / hfq_open - 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 98 / 反证 58 / 联合 98 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.76% |
| `bt.beta` | 0.99100 |
| `bt.excess_0x` | -4.25% |
| `bt.excess_1x` | -6.83% |
| `bt.excess_2x` | -9.34% |
| `bt.ir` | -0.58940 |
| `bt.sharpe` | 0.07370 |
| `bt.turnover` | 10.48130 |
| `challenge.causal_high_vol_ic` | 0.07712 |
| `challenge.causal_low_vol_ic` | 0.01520 |
| `challenge.corr_log_float_mv` | -0.16380 |
| `challenge.corr_low_turn60` | 0.09550 |
| `challenge.corr_mom_230_20` | -0.02560 |
| `challenge.corr_ret5` | -0.35510 |
| `challenge.corr_rolling_beta60` | -0.03020 |
| `challenge.corr_vol10` | -0.23520 |
| `challenge.coverage` | 0.98940 |
| `challenge.daily_rank_autocorr` | 0.92520 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 13.90000 |
| `challenge.mean_ic` | 0.03049 |
| `challenge.nw_t10` | 2.49190 |
| `main.causal_high_vol_ic` | 0.05080 |
| `main.causal_low_vol_ic` | 0.03147 |
| `main.corr_log_float_mv` | -0.25670 |
| `main.corr_low_turn60` | 0.23980 |
| `main.corr_mom_230_20` | -0.26930 |
| `main.corr_ret5` | -0.17090 |
| `main.corr_rolling_beta60` | -0.07330 |
| `main.corr_vol10` | -0.28280 |
| `main.coverage` | 0.98940 |
| `main.daily_rank_autocorr` | 0.97420 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.80400 |
| `main.full_ic` | 0.01131 |
| `main.implied_turnover` | 5.24000 |
| `main.mean_ic` | 0.03624 |
| `main.nw_t10` | 2.96620 |
| `main.partial_ic` | 0.02565 |
| `main.partial_t` | 3.67700 |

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

- **[c1]**（置信度：`medium`）放量反转信号的预测方向主要来自成交量波动率放大与日内价格方向背离的共振，而非成交量绝对水平；60 日平滑在理论上应保留该方向并显著压低换手。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：动态中证500成分股，双周调仓，2023-01-09 至 2025-12-23 密封留出窗口 · 边界限制：该机制解释尚未被独立因果设计直接识别；平滑后换手仍高于可交易区间，假设的换手控制部分未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项在密封留出窗口的平均秩相关为正且 NW t(10) 超过常规阈值，两个子期方向一致为正；但完整控制残差 IC 为正而 t 值未达到常规显著性阈值，程序化门禁裁决为 rejects。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项 60 日平滑版本，全样本及 2023-2024、2025 子期 · 边界限制：完整控制后预测增量不显著，不能声称全部门禁通过；部分控制残差显著仅说明在有限控制集下仍有增量。
- **[c3]**（置信度：`high`）主项双周换手率处于高位，0x 毛超额为负，1x 与 2x 实盘成本下超额进一步恶化；换手侵蚀是收益结构中的主要可观测压力，而非成本前已稳定为正。
  - 依据：`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`main.implied_turnover` · 适用范围：主项双周调仓回测，含 0x/1x/2x 成本情景 · 边界限制：回测超额为负且 IR 为负，不能把 IC 为正直接等同于可交易策略；成本假设与执行滑点未在证据中分解。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证对照项的平均秩相关与 NW t(10) 显著为正，语义裁决为 aligned；这提示主项信号可能部分承载与短周期反转、波动率或流动性暴露相关的共同成分，而非仅由成交量波动率共振机制独立驱动。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10`、`challenge.corr_log_float_mv`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv` · 适用范围：主项与 20 日反证对照项的相关结构及反证语义 · 边界限制：反证语义仅用于稳健性/竞争解释，不替代程序化门禁；相关结构不能单独识别因果来源。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）60 日平滑虽降低了隐含换手，但主项换手仍处于高位，且主项与反证项均显示与低换手、动量、波动率及规模因子存在不可忽略的相关；因此“保留方向同时把换手压至可交易区间”的目标未被证据充分支持。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.daily_rank_autocorr` · 适用范围：主项与反证项的换手、因子相关及日度秩自相关 · 边界限制：相关暴露可能随样本期变化；未提供交易成本敏感性之外的容量与冲击成本估计。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应检验在更严格的中期平滑或换手约束下，成交量波动率与日内方向背离的共振是否仍能提供完整控制后的显著增量，并做成本后净超额与容量压力测试。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：动态中证500成分股，双周调仓，密封留出窗口之外的前瞻验证 · 边界限制：需要独立样本与预注册的换手/成本阈值，避免在同一窗口内调参。
