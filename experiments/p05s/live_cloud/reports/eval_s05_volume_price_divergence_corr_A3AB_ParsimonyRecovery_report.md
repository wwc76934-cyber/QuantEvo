# 收盘收益率与成交金额变化的滚动量价相关性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股日收盘收益率与当日成交金额变化率之间的中期滚动相关性（区分量价齐升/缩量下跌的协同结构与放量滞涨/缩量虚涨的背离结构），是否具有独立于反转、换手率与波动率的五日预测价值？请设计有辨别力的反证并评估双周成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(corr(ret(hfq_close, 1), ret(amount, 1), 20), 20))`
- **反证表达式**：`neutral(-rolling_mean(spearman_corr(ret(hfq_close, 1), ret(amount, 1), 20), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 40 / 联合 40 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.29% |
| `bt.beta` | 0.87600 |
| `bt.excess_0x` | -2.42% |
| `bt.excess_1x` | -5.44% |
| `bt.excess_2x` | -8.37% |
| `bt.ir` | -0.77830 |
| `bt.sharpe` | 0.16400 |
| `bt.turnover` | 12.12450 |
| `challenge.causal_high_vol_ic` | 0.00190 |
| `challenge.causal_low_vol_ic` | 0.01225 |
| `challenge.corr_log_float_mv` | -0.04630 |
| `challenge.corr_low_turn60` | 0.17850 |
| `challenge.corr_mom_230_20` | -0.03650 |
| `challenge.corr_ret5` | -0.01730 |
| `challenge.corr_rolling_beta60` | -0.09580 |
| `challenge.corr_vol10` | -0.15370 |
| `challenge.coverage` | 0.99570 |
| `challenge.daily_rank_autocorr` | 0.99590 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 6.85000 |
| `challenge.mean_ic` | 0.00969 |
| `challenge.nw_t10` | 1.41740 |
| `main.causal_high_vol_ic` | 0.00649 |
| `main.causal_low_vol_ic` | 0.01205 |
| `main.corr_log_float_mv` | -0.03340 |
| `main.corr_low_turn60` | 0.16280 |
| `main.corr_mom_230_20` | -0.01210 |
| `main.corr_ret5` | -0.01530 |
| `main.corr_rolling_beta60` | -0.10000 |
| `main.corr_vol10` | -0.14740 |
| `main.coverage` | 0.99570 |
| `main.daily_rank_autocorr` | 0.99580 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.38100 |
| `main.full_ic` | 0.00194 |
| `main.implied_turnover` | 6.98000 |
| `main.mean_ic` | 0.01068 |
| `main.nw_t10` | 1.64750 |
| `main.partial_ic` | 0.00698 |
| `main.partial_t` | 1.28000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）个股日收盘收益与成交金额变化率的20日滚动相关（取负，即量价背离/缩量虚涨或放量滞涨结构得分更高）在20日平滑与行业中性化后，其五日预测力独立于反转、换手率与波动率，且双周换手可被压至14x以下，使1x费后超额不被成本吞噬。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设在本次评估中未获支持：主项IC与全控制残差IC均未达显著性门槛，1x成本超额为负，换手高于假设上限。

### 条件性前提与机制设想

- **[c3]**（置信度：`medium`）在给定控制变量集合下，部分控制残差IC为正但t值低于预设门槛；完整控制残差IC为正且t值远低于预设门槛。这仅表明在该线性控制设定下未观察到显著的增量预测力，不能据此确定反转、换手率或波动率是唯一驱动因素，也不能给出各驱动因素的归因份额。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号对反转、换手率、波动率等控制变量的残差检验 · 边界限制：残差IC接近零且不显著，控制变量集合之外仍可能存在其他共同驱动或非线性关系；结论依赖于所选控制变量与线性残差设定。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正但未达预设门槛，NW t(10)低于预设显著性门槛；分期方向一致为正，但2023-2024子期IC与t值均弱于2025子期。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号全样本与分期 · 边界限制：仅描述统计显著性，不构成因果推断；分期样本量不均衡。
- **[c4]**（置信度：`high`）回测中0x、1x与2x成本下超额均为负，IR为负，双周换手高于假设的14x上限，换手负担是成本吞噬超额的直接来源。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.turnover` · 适用范围：主项信号双周调仓回测 · 边界限制：回测边界受物理截断约束，换手与成本估算依赖给定费率假设。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证（Spearman相关版本）的平均IC为正但NW t(10)低于2，语义裁决为unknown，未能提供显著为正的稳健性反证；同时主项与低换手60日因子呈正相关，指向信号更偏向低换手股票而非高换手，与“换手负担来自高换手暴露”的竞争解释方向相反。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：反证语义与因子相关性结构 · 边界限制：反证语义裁决为unknown，不能据此确认或排除竞争机制；相关性为全样本静态相关。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为rejects，历史七项门禁中仅主项IC门槛与分期方向一致通过，其余门禁未通过；主项与波动率、滚动beta及流通市值存在负相关，信号可能部分承载波动率与规模暴露，且高波动与低波动分组IC差异提示条件异质性。
  - 依据：`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_log_float_mv`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：门禁裁决与因子暴露结构 · 边界限制：相关性不能确定暴露方向与因果；分组IC差异未做正式交互检验。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同成分股池上检验该量价结构信号的条件异质性（如按波动率与换手分层），并评估降低换手（如延长平滑窗口或设置缓冲带）后1x成本超额能否转正。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`bt.turnover`、`bt.excess_1x` · 适用范围：后续研究设计 · 边界限制：属于研究建议，尚未执行，不构成对当前结论的修正。
