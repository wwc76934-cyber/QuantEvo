# 收盘收益率与成交金额变化的滚动量价相关性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股日收盘收益率与当日成交金额变化率之间的中期滚动相关性（区分量价齐升/缩量下跌的协同结构与放量滞涨/缩量虚涨的背离结构），是否具有独立于反转、换手率与波动率的五日预测价值？请设计有辨别力的反证并评估双周成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-positive(spearman_corr(ret(hfq_close, 1), ret(amount, 1), 40)) + 1.5 * negative(spearman_corr(ret(hfq_close, 1), ret(amount, 1), 40)) - 0.5 * ts_rank(safe_div(rolling_std(ret(hfq_close, 1), 20), rolling_mean(rolling_std(ret(hfq_close, 1), 20), 60)), 60))`
- **反证表达式**：`rank(-spearman_corr(ret(hfq_close, 1), ret(amount, 1), 40) - 0.6 * ret(hfq_close, 5) - 0.4 * safe_div(turn, rolling_mean(turn, 60)) - 0.3 * ts_rank(rolling_std(ret(hfq_close, 1), 20), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 139 / 反证 80 / 联合 139 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.97% |
| `bt.beta` | 0.86030 |
| `bt.excess_0x` | -2.21% |
| `bt.excess_1x` | -5.73% |
| `bt.excess_2x` | -9.11% |
| `bt.ir` | -0.67960 |
| `bt.sharpe` | 0.14650 |
| `bt.turnover` | 14.05480 |
| `challenge.causal_high_vol_ic` | 0.07645 |
| `challenge.causal_low_vol_ic` | 0.02926 |
| `challenge.corr_log_float_mv` | -0.06990 |
| `challenge.corr_low_turn60` | 0.13260 |
| `challenge.corr_mom_230_20` | 0.00160 |
| `challenge.corr_ret5` | -0.31680 |
| `challenge.corr_rolling_beta60` | -0.11880 |
| `challenge.corr_vol10` | -0.39320 |
| `challenge.coverage` | 0.99330 |
| `challenge.daily_rank_autocorr` | 0.86280 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 11.47000 |
| `challenge.mean_ic` | 0.04091 |
| `challenge.nw_t10` | 3.76900 |
| `main.causal_high_vol_ic` | 0.04311 |
| `main.causal_low_vol_ic` | 0.02263 |
| `main.corr_log_float_mv` | -0.05800 |
| `main.corr_low_turn60` | 0.18820 |
| `main.corr_mom_230_20` | -0.01020 |
| `main.corr_ret5` | -0.16000 |
| `main.corr_rolling_beta60` | -0.14180 |
| `main.corr_vol10` | -0.36130 |
| `main.coverage` | 0.99330 |
| `main.daily_rank_autocorr` | 0.96580 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.04500 |
| `main.full_ic` | 0.00024 |
| `main.implied_turnover` | 8.37000 |
| `main.mean_ic` | 0.02769 |
| `main.nw_t10` | 2.69220 |
| `main.partial_ic` | 0.01462 |
| `main.partial_t` | 2.44800 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，个股约40日收盘收益与成交金额变化率的滚动秩相关所刻画的“协同-背离”非对称结构，在剔除反转、换手率与波动率后仍对后续五日收益具有预测力，且背离端的预测强度应强于协同端。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.partial_t` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，五日预测窗口 · 边界限制：该假设的增量部分仅得到部分控制残差的初步支持，完整控制后证据不足；背离端强于协同端的非对称性未在给定签名统计中单独检验。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且统计显著，分期方向一致为正；部分控制残差 IC 为正且显著，但完整控制残差 IC 接近零且不显著，说明主项信号在同时控制反转、换手率与波动率后增量预测力基本消失。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，全样本与分期 · 边界限制：完整控制残差 IC 的正负与显著性以程序签名统计为准；分期中2025年主项 NW t 值低于常规阈值，稳定性有限。
- **[c3]**（置信度：`high`）主项组合在零成本、1x 与 2x 交易成本下的超额收益均为负，且换手负担较高，双周调仓成本进一步侵蚀收益；因此双周成本评估不支持该信号具备可交易的经济价值。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项组合回测，2023-01-16至2025-12-22执行窗口 · 边界限制：回测结果受调仓频率、成本假设与样本区间影响；零成本超额已为负，成本并非唯一拖累因素。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（在滚动相关基础上显式扣除五日反转、换手率与波动率）的平均秩相关显著为正，且与主项存在明显相关性结构差异；这提示主项的部分预测力可能来自与反转、换手率及波动率因子的共同暴露，而非独立的量价协同-背离机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_vol10`、`challenge.corr_ret5`、`challenge.corr_low_turn60`、`challenge.corr_vol10` · 适用范围：反证项与主项的因子暴露对比 · 边界限制：反证语义裁决为 unknown，且反证项与主项构造不同，不能直接等同于对主项机制的证伪；相关性符号仅反映暴露方向，不构成因果归因。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为 rejects：完整控制残差未通过显著性门槛，1x 与 2x 成本下超额均为负，因此不能声称全部门禁通过；主项信号的可交易性与独立增量价值均未获确认。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：程序化门禁与回测结论 · 边界限制：门禁为固定阈值规则，可能对样本区间与因子定义敏感；但当前证据不足以支持正向结论。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应在更严格的正交化框架下检验滚动量价相关对反转、换手率与波动率的增量信息，并单独检验协同端与背离端的非对称预测强度，同时采用更低换手的信号构造以评估成本可行性。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.turnover`、`challenge.mean_ic` · 适用范围：后续研究设计 · 边界限制：需避免在同一数据上重复调参导致过拟合；应使用独立样本外区间验证。
