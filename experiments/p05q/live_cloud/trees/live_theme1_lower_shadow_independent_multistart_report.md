# 动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(safe_div(rolling_std(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20), rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20)) > 1, 0, rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20)))`
- **反证表达式**：`rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20))`
- **回看窗口 / 最小截面 / 成员口径**：20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.16% |
| `bt.beta` | 0.72600 |
| `bt.excess_0x` | 0.90% |
| `bt.excess_1x` | -2.99% |
| `bt.excess_2x` | -6.72% |
| `bt.ir` | -0.38950 |
| `bt.sharpe` | 0.35520 |
| `bt.turnover` | 15.09530 |
| `challenge.causal_high_vol_ic` | 0.01120 |
| `challenge.causal_low_vol_ic` | 0.02342 |
| `challenge.corr_log_float_mv` | -0.01690 |
| `challenge.corr_low_turn60` | 0.29590 |
| `challenge.corr_mom_230_20` | 0.00550 |
| `challenge.corr_ret5` | -0.03180 |
| `challenge.corr_rolling_beta60` | -0.31550 |
| `challenge.corr_vol10` | -0.34980 |
| `challenge.coverage` | 0.99320 |
| `challenge.daily_rank_autocorr` | 0.95450 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 10.39000 |
| `challenge.mean_ic` | 0.02040 |
| `challenge.nw_t10` | 1.97160 |
| `main.causal_high_vol_ic` | 0.00569 |
| `main.causal_low_vol_ic` | 0.02326 |
| `main.corr_log_float_mv` | -0.01200 |
| `main.corr_low_turn60` | 0.29410 |
| `main.corr_mom_230_20` | 0.01350 |
| `main.corr_ret5` | -0.03240 |
| `main.corr_rolling_beta60` | -0.31500 |
| `main.corr_vol10` | -0.34600 |
| `main.coverage` | 0.99320 |
| `main.daily_rank_autocorr` | 0.93730 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.91000 |
| `main.full_ic` | -0.00342 |
| `main.implied_turnover` | 10.85000 |
| `main.mean_ic` | 0.01892 |
| `main.nw_t10` | 1.86830 |
| `main.partial_ic` | 0.00693 |
| `main.partial_t` | 1.76300 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）个股下影线占振幅比例的近20日离散度越小，代表盘中承接结构越稳定，其未来5日收益应更高；离散度大的个股下影线信号应被压降。
  - 依据：`main.mean_ic`、`main.causal_low_vol_ic`、`main.causal_high_vol_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外区间，5日预测窗口 · 边界限制：该假设为方向性论断，主项NW t值未达门禁阈值，且低波动组与高波动组IC差异仅提供分组方向证据，不足以确认离散度压降机制。

### 条件性前提与机制设想

- **[c6]**（置信度：`low`）若离散度压降确实剔除了单日噪声，则低波动组IC应高于高波动组；回执显示低波动组IC高于高波动组，方向与假设一致，但对照项整体IC略高于主项，提示压降操作可能未产生净增量。
  - 依据：`main.causal_low_vol_ic`、`main.causal_high_vol_ic`、`challenge.mean_ic`、`main.mean_ic` · 适用范围：动态中证500样本外区间分组IC对比 · 边界限制：分组IC差异未附显著性检验，且对照项与主项IC差距很小，无法据此确认压降机制的有效性。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`medium`）主项信号在样本外区间平均秩相关为正，且2023-2024与2025两个分期方向一致为正；但NW t值未达到门禁阈值，分期显著性在2025年明显减弱。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：动态中证500，样本外717个交易日，覆盖率接近全覆盖 · 边界限制：平均秩相关为正但统计显著性不足，且2025年分期t值接近零，信号稳定性存疑。
- **[c3]**（置信度：`high`）主项信号与10日波动率、60日滚动beta呈负相关，与低换手因子呈正相关，与5日收益、230-20动量、对数流通市值相关性较弱；对照项（未做离散度压降的20日下影线均值）平均秩相关略高于主项。
  - 依据：`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`challenge.mean_ic`、`challenge.corr_vol10`、`challenge.corr_low_turn60` · 适用范围：动态中证500样本外区间 · 边界限制：相关性为截面秩相关，不能直接推断因果；对照项略高提示离散度压降可能未带来增量信息。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）若主项信号的正向预测力主要来自其与低换手、低波动特征的暴露，则离散度压降本身可能并非独立信息源；部分控制残差IC为正但t值未达门禁，完整控制残差IC转为负值，提示信号在控制传统量价因子后独立增量有限。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_low_turn60`、`main.corr_vol10` · 适用范围：动态中证500样本外区间，控制传统量价因子后的残差检验 · 边界限制：控制变量集的具体构成未在回执中展开，残差IC的符号反转需结合控制集解释，不能排除控制集过度吸收信号的可能。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t值、部分控制与完整控制残差显著性、1x与2x交易成本下超额收益均未通过；回测换手率较高，费后超额在1x与2x成本下为负，表明该信号在当前框架下不具备可交易费后收益。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe`、`main.implied_turnover`、`main.daily_rank_autocorr` · 适用范围：TS-CSNet_V2双周Top50回测框架，2023-2025 · 边界限制：回测框架为双周调仓Top50，换手与成本假设可能放大费后拖累；门禁未通过意味着结论仅适用于当前设定，不能外推至其他调仓频率或成本结构。
