# 收盘收益率与成交金额变化的滚动量价相关性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股日收盘收益率与当日成交金额变化率之间的中期滚动相关性（区分量价齐升/缩量下跌的协同结构与放量滞涨/缩量虚涨的背离结构），是否具有独立于反转、换手率与波动率的五日预测价值？请设计有辨别力的反证并评估双周成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-rolling_mean(corr(ret(hfq_close, 1), ret(amount, 1), 20) - rolling_mean(corr(ret(hfq_close, 1), ret(amount, 1), 20), 20) * 0 - rolling_mean(corr(ret(hfq_close, 1), ret(amount, 1), 20), 20) * 0, 5))`
- **反证表达式**：`rank(-rolling_mean(corr(ret(hfq_close, 1), ret(amount, 1), 60), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 44 / 反证 80 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.10% |
| `bt.beta` | 0.85650 |
| `bt.excess_0x` | 1.09% |
| `bt.excess_1x` | -2.86% |
| `bt.excess_2x` | -6.66% |
| `bt.ir` | -0.35180 |
| `bt.sharpe` | 0.30230 |
| `bt.turnover` | 15.37010 |
| `challenge.causal_high_vol_ic` | -0.00423 |
| `challenge.causal_low_vol_ic` | 0.02796 |
| `challenge.corr_log_float_mv` | -0.03540 |
| `challenge.corr_low_turn60` | 0.31250 |
| `challenge.corr_mom_230_20` | -0.07290 |
| `challenge.corr_ret5` | 0.00750 |
| `challenge.corr_rolling_beta60` | -0.23350 |
| `challenge.corr_vol10` | -0.18760 |
| `challenge.coverage` | 0.99110 |
| `challenge.daily_rank_autocorr` | 0.99890 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.07000 |
| `challenge.mean_ic` | 0.02001 |
| `challenge.nw_t10` | 1.97120 |
| `main.causal_high_vol_ic` | 0.04602 |
| `main.causal_low_vol_ic` | 0.02106 |
| `main.corr_log_float_mv` | -0.05440 |
| `main.corr_low_turn60` | 0.19370 |
| `main.corr_mom_230_20` | 0.02730 |
| `main.corr_ret5` | -0.10440 |
| `main.corr_rolling_beta60` | -0.16840 |
| `main.corr_vol10` | -0.25390 |
| `main.coverage` | 0.99110 |
| `main.daily_rank_autocorr` | 0.98760 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.53200 |
| `main.full_ic` | 0.00766 |
| `main.implied_turnover` | 11.49000 |
| `main.mean_ic` | 0.02722 |
| `main.nw_t10` | 2.94310 |
| `main.partial_ic` | 0.01447 |
| `main.partial_t` | 2.62500 |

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

- **[c1]**（置信度：`medium`）个股日收盘收益与当日成交额变化率的中期滚动相关性刻画量价协同与背离结构；在剥离短期反转、换手率变化与波动率后，负相关（背离）仍预测未来5日更高收益，协同结构对应情绪驱动的过度反应。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01至2025-12，5日预测窗口 · 边界限制：该假设的增量部分在完整控制下未获统计支持，且成本调整后超额为负。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且NW t(10)超过2，分期方向一致为正；部分控制残差IC为正且t超过2，但完整控制残差IC虽为正，其t(10)未达到2，历史门禁第5项未通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号全样本与分期检验 · 边界限制：完整控制后增量显著性不足，不能声称独立于反转、换手率与波动率的预测价值已确立。
- **[c3]**（置信度：`high`）回测在零成本下超额为正，但在1x与2x交易成本下超额均为负，且换手负担高，历史门禁第6项未通过；程序化裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir` · 适用范围：双周调仓回测，2023-01至2025-12 · 边界限制：成本后超额为负，策略经济价值不成立；高换手是主要拖累。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（60日滚动相关性）平均IC为正但NW t(10)略低于2，语义裁决为unknown；其与低换手60日指标呈正相关，指向更低原始换手，且与波动率、滚动beta呈负相关，提示主项信号可能部分由换手与波动率暴露驱动，而非独立的量价背离机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`challenge.corr_vol10`、`challenge.corr_rolling_beta60`、`main.corr_low_turn60`、`main.corr_vol10` · 适用范围：反证对照与相关性结构 · 边界限制：反证语义裁决为unknown，无法据此确认或排除竞争解释；相关性为横截面秩相关，非因果证据。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与反证项均存在高日度秩自相关与较高隐含换手，且2025年分期NW t(10)低于2，样本后段显著性减弱；完整控制残差与成本后超额均未通过门禁，结论受换手负担与分期稳定性限制。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.implied_turnover`、`challenge.implied_turnover`、`main.days`、`main.coverage` · 适用范围：样本期与信号稳定性 · 边界限制：高自相关可能高估有效样本量；覆盖率为样本内统计，未覆盖样本外泛化。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）需在完整控制框架下检验量价背离信号的增量信息，并设计低换手实现方式（如延长持有期或信号平滑）以评估成本后超额是否转正。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.turnover` · 适用范围：后续验证设计 · 边界限制：当前证据不足以支持该信号可直接用于交易。
