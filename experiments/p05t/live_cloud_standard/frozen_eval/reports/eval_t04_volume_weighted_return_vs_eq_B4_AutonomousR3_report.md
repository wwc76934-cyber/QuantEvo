# 成交金额加权收益率与等权收益率差值的增量反证（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期内以成交金额加权的平均日收盘收益率减去同期等权平均日收盘收益率（衡量资金集中成交日是否集中在上涨日或下跌日），是否相对单纯等权累计收益率具有可检验的增量预测价值？请以等权收益率为反证并评估成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(spearman_corr(safe_div(amount, rolling_sum(amount, 60)), ret(hfq_close, 1), 60))`
- **反证表达式**：`rank(rolling_sum(ret(hfq_close, 1), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 119 / 反证 61 / 联合 119 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 9.73% |
| `bt.beta` | 1.09730 |
| `bt.excess_0x` | 3.50% |
| `bt.excess_1x` | 0.46% |
| `bt.excess_2x` | -2.50% |
| `bt.ir` | 0.14770 |
| `bt.sharpe` | 0.39050 |
| `bt.turnover` | 11.50930 |
| `challenge.causal_high_vol_ic` | -0.05754 |
| `challenge.causal_low_vol_ic` | -0.01261 |
| `challenge.corr_log_float_mv` | 0.27530 |
| `challenge.corr_low_turn60` | -0.13540 |
| `challenge.corr_mom_230_20` | 0.30500 |
| `challenge.corr_ret5` | 0.23070 |
| `challenge.corr_rolling_beta60` | 0.02340 |
| `challenge.corr_vol10` | 0.23570 |
| `challenge.coverage` | 0.98720 |
| `challenge.daily_rank_autocorr` | 0.97550 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.41000 |
| `challenge.mean_ic` | -0.02370 |
| `challenge.nw_t10` | -1.54950 |
| `main.causal_high_vol_ic` | -0.01287 |
| `main.causal_low_vol_ic` | -0.03016 |
| `main.corr_log_float_mv` | 0.13890 |
| `main.corr_low_turn60` | -0.23250 |
| `main.corr_mom_230_20` | 0.10800 |
| `main.corr_ret5` | 0.12980 |
| `main.corr_rolling_beta60` | 0.16410 |
| `main.corr_vol10` | 0.24850 |
| `main.coverage` | 0.98720 |
| `main.daily_rank_autocorr` | 0.97610 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.56500 |
| `main.full_ic` | -0.00288 |
| `main.implied_turnover` | 5.39000 |
| `main.mean_ic` | -0.02589 |
| `main.nw_t10` | -2.49140 |
| `main.partial_ic` | -0.01174 |
| `main.partial_t` | -2.05500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）成交金额占比与当日收盘收益的中期秩相关若显著为正，则放量日系统性对应上涨日，反映资金追涨/拥挤交易，未来5日可能因拥挤反转而跑输；该信号应作为负向预测信号，且与单纯等权累计收益的价格趋势机制不同，应提供可检验的增量信息。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，中期窗口，未来5日预测 · 边界限制：该假设依赖量价方向一致性可刻画拥挤交易的前提，且需与等权累计收益的增量区分；当前证据未支持其正向增量预测价值。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且绝对值未达到历史门禁的显著正阈值，NW t(10)为负且未达到正显著阈值；分期方向亦未呈现一致为正。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：sealed_holdout评估窗口，动态中证500成分股 · 边界限制：主项统计为负向，不能支持原假设所要求的正向预测方向；分期一致性未通过。
- **[c3]**（置信度：`high`）在部分控制与完整控制下，主项残差IC均为负且未达到正显著阈值；完整控制残差IC的t统计量为负。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：控制等权累计收益等挑战变量后的增量检验 · 边界限制：残差IC为负，说明在控制反证变量后未观察到正向增量预测价值。
- **[c4]**（置信度：`high`）回测在0x成本下超额为正，但在1x成本下超额接近零，在2x成本下超额为负；换手水平较高。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：动态中证500成分股回测，含交易成本情景 · 边界限制：成本后超额未能在1x与2x情景下保持为正，高换手对净超额形成明显侵蚀。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）等权累计收益率作为反证变量，其平均秩相关为负且未达到正显著阈值；反证语义裁决为unknown，不能据此认定主项具有独立于价格趋势的增量信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：反证变量与主项的增量对照 · 边界限制：反证语义为unknown，且历史第7项对照参考未通过；反证结果不替代主项门禁裁决。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史7项门禁均未通过；因此不能声称主项或反证项全部通过，也不能将负向主项IC解释为唯一机制或主要来源。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：统一协议E_T-1.0门禁裁决 · 边界限制：裁决仅反映当前样本与门禁设定；负向IC与成本后超额不足以支持原假设的正向增量预测价值。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在不同市场状态与更细窗口下检验量价方向一致性信号的符号稳定性，并单独评估其与等权累计收益的增量区分度及成本敏感性。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic`、`bt.turnover` · 适用范围：未来研究设计 · 边界限制：当前证据不支持原假设方向，未来测试需避免以负向结果反推唯一机制。
