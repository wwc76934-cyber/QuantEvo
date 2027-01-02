# 动态中证500中，个股过去十个交易日隔夜跳空收益的均值能否预测未来五日超（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股过去十个交易日隔夜跳空收益的均值能否预测未来五日超额表现？请控制行业、规模与常见量价风格，检验真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 10))`
- **反证表达式**：`rank(rolling_mean(hfq_close / hfq_open - 1, 10))`
- **回看窗口 / 最小截面 / 成员口径**：11 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -11.40% |
| `bt.beta` | 0.94030 |
| `bt.excess_0x` | -6.79% |
| `bt.excess_1x` | -11.74% |
| `bt.excess_2x` | -16.35% |
| `bt.ir` | -1.99900 |
| `bt.sharpe` | -0.41190 |
| `bt.turnover` | 18.38090 |
| `challenge.causal_high_vol_ic` | -0.07176 |
| `challenge.causal_low_vol_ic` | -0.02729 |
| `challenge.corr_log_float_mv` | 0.06800 |
| `challenge.corr_low_turn60` | -0.04670 |
| `challenge.corr_mom_230_20` | 0.00180 |
| `challenge.corr_ret5` | 0.53550 |
| `challenge.corr_rolling_beta60` | -0.00150 |
| `challenge.corr_vol10` | 0.21760 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.87970 |
| `challenge.days` | 2425.00000 |
| `challenge.implied_turnover` | 24.17000 |
| `challenge.mean_ic` | -0.04247 |
| `challenge.nw_t10` | -7.43550 |
| `main.causal_high_vol_ic` | -0.00459 |
| `main.causal_low_vol_ic` | 0.00781 |
| `main.corr_log_float_mv` | 0.04270 |
| `main.corr_low_turn60` | 0.12060 |
| `main.corr_mom_230_20` | -0.01500 |
| `main.corr_ret5` | 0.13730 |
| `main.corr_rolling_beta60` | -0.03390 |
| `main.corr_vol10` | -0.11210 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.90110 |
| `main.days` | 2425.00000 |
| `main.full_ctrl_t10` | 4.89800 |
| `main.full_ic` | 0.01042 |
| `main.implied_turnover` | 21.81000 |
| `main.mean_ic` | 0.00358 |
| `main.nw_t10` | 1.19400 |
| `main.partial_ic` | 0.00751 |
| `main.partial_t` | 3.22500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）过去十个交易日隔夜跳空收益均值越高，个股未来五日超额收益越高；该信息可能来自隔夜定价与日内承接的分离，而非规模、行业或常见量价风格。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：动态中证500成分股，探索窗口2010-01-04至2019-12-23 · 边界限制：主项平均秩相关与NW t值未达门禁阈值，分期方向不一致，核心假设未获程序化裁决支持。

### 条件性前提与机制设想

- **[c6]**（置信度：`low`）若隔夜跳空均值的信息主要在高波动或特定市场状态下生效，则高波动与低波动分组IC的差异可能解释主项整体显著性不足；当前高波动分组IC为负、低波动分组IC为正，提示条件性有效而非全域有效。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：动态中证500，探索窗口波动分组 · 边界限制：分组IC为条件性观察，未做正式交互检验，不能据此确认状态依赖机制。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在探索窗口内的平均秩相关为正但未达门禁阈值，NW t值亦未达显著性要求；分期看，早期子期方向为负，后期子期方向为正，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：动态中证500，探索窗口全样本及两个子期 · 边界限制：仅描述统计方向与显著性，不构成因果机制证据。
- **[c3]**（置信度：`high`）在部分控制与完整控制残差检验中，主项残差IC为正且t值达到门禁要求；但主项原始平均秩相关、分期方向一致性及交易成本后超额收益等门禁均未通过，程序化裁决为rejects。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：动态中证500，探索窗口及2015-2019回测 · 边界限制：控制残差显著与原始信号不显著并存，且回测超额在1x与2x成本下均为负，整体策略未通过门禁。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）若隔夜跳空均值与低换手、短期反转等量价风格存在相关性，则主项残差IC的显著性可能部分反映风格暴露而非独立隔夜定价信息；对照项（日内收益均值）平均秩相关显著为负，提示隔夜与日内收益方向相反，需警惕信号方向被风格或构造方式混淆。
  - 依据：`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_vol10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：动态中证500，探索窗口 · 边界限制：相关性为横截面秩相关，不能直接推断因果或排除其他未控制风格。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项信号日度秩自相关较高、隐含换手较高，且回测换手亦高；在1x与2x交易成本下超额收益均为负，说明真实交易成本对策略可行性构成实质约束。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：动态中证500，2015-2019回测引擎 · 边界限制：回测引擎为双周Top50构造，换手与成本估计依赖该实现，未覆盖其他调仓频率。
