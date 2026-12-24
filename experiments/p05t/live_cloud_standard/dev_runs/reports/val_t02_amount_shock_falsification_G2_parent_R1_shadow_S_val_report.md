# 放量上涨与放量下跌成交金额变化率的竞争假设检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，成交金额变化率在上涨日与下跌日对未来五日收益的预测方向是否相反？请将无方向成交金额变化率作为竞争解释进行严格反证。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(sign(hfq_close / hfq_open - 1) * (safe_div(amount, rolling_mean(amount, 20)) - 1))`
- **反证表达式**：`rank(safe_div(amount, rolling_mean(amount, 20)) - 1)`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -10.02% |
| `bt.beta` | 0.95850 |
| `bt.excess_0x` | -7.05% |
| `bt.excess_1x` | -13.17% |
| `bt.excess_2x` | -18.90% |
| `bt.ir` | -1.30190 |
| `bt.sharpe` | -0.43950 |
| `bt.turnover` | 22.65250 |
| `challenge.causal_high_vol_ic` | -0.02617 |
| `challenge.causal_low_vol_ic` | -0.01485 |
| `challenge.corr_log_float_mv` | 0.04990 |
| `challenge.corr_low_turn60` | 0.07640 |
| `challenge.corr_mom_230_20` | -0.01390 |
| `challenge.corr_ret5` | 0.44550 |
| `challenge.corr_rolling_beta60` | -0.02880 |
| `challenge.corr_vol10` | 0.12880 |
| `challenge.coverage` | 0.99860 |
| `challenge.daily_rank_autocorr` | 0.62270 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 24.23000 |
| `challenge.mean_ic` | -0.01720 |
| `challenge.nw_t10` | -2.35720 |
| `main.causal_high_vol_ic` | -0.00905 |
| `main.causal_low_vol_ic` | -0.00434 |
| `main.corr_log_float_mv` | -0.00790 |
| `main.corr_low_turn60` | -0.01150 |
| `main.corr_mom_230_20` | -0.01610 |
| `main.corr_ret5` | 0.10330 |
| `main.corr_rolling_beta60` | 0.00990 |
| `main.corr_vol10` | 0.01770 |
| `main.coverage` | 0.99860 |
| `main.daily_rank_autocorr` | -0.02350 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -1.43100 |
| `main.full_ic` | -0.00281 |
| `main.implied_turnover` | 24.88000 |
| `main.mean_ic` | -0.00532 |
| `main.nw_t10` | -1.54590 |
| `main.partial_ic` | -0.00437 |
| `main.partial_t` | -1.91100 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，方向化成交金额变化率对未来5日收益的预测方向依赖于当日价格方向：上涨日放量对应未来5日收益偏正，下跌日放量对应未来5日收益偏负；若该方向依赖成立，方向化指标应显著优于无方向成交金额变化率。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.nw_t10`、`challenge.nw_t10` · 适用范围：动态中证500成分股，验证期2020-01-16至2022-12-21，20日成交金额滚动均值基准，未来5日收益预测 · 边界限制：该假设为待检验命题，本证据包未提供支持性显著结果；方向化与无方向指标均未呈现正向预测能力。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项方向化成交金额变化率的平均秩相关为负且绝对值很小，Newey-West t统计量未达到常规显著性门槛；分期看2020-2021与2022两个子区间方向均为负，均不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：验证期全样本及两个子区间 · 边界限制：仅覆盖验证期与动态中证500成分股，样本天数有限；负向且不显著的结果不能直接外推为方向化指标在其他市场状态下无效。
- **[c3]**（置信度：`high`）在加入部分控制与完整控制后，主项残差IC仍为负且t统计量不显著，完整控制残差IC的t统计量绝对值低于2；同时主项在1x与2x交易成本下的超额收益均为负，组合换手率处于较高水平，年化收益与信息比率亦为负。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir` · 适用范围：验证期回测边界内，76次调仓，含成本情景 · 边界限制：成本情景为程序设定的1x/2x线性成本假设，未刻画冲击成本的时变结构；高换手下的成本敏感性可能被低估或高估。
- **[c5]**（置信度：`high`）主项与无方向竞争指标在验证期均未通过历史七项门禁中的正向门槛，程序化裁决为拒绝；主项平均秩相关、NW t统计量、分期方向一致性、部分与完整控制残差、成本后超额等均未满足正向要求。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：验证期全样本，程序化门禁裁决 · 边界限制：门禁为预设阈值规则，拒绝结论依赖于阈值设定与验证期窗口；不排除在其他样本期或参数下出现不同结果。

### 经济机制解读

- **[c6]**（置信度：`medium`）方向化指标与短期收益的相关性明显高于无方向指标，且其日度秩自相关接近零，提示方向化构造可能更多捕捉了与短期价格反转相关的成分，而非增量资金追涨或恐慌抛售的方向性机制。
  - 依据：`main.corr_ret5`、`challenge.corr_ret5`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr` · 适用范围：验证期相关性诊断 · 边界限制：相关性诊断仅为描述性证据，不能确立因果机制；短期收益相关可能同时反映反转、流动性或微观结构噪声。

### 竞争解释与反证分析

- **[c4]**（置信度：`high`）无方向成交金额变化率作为竞争解释，其平均秩相关为负且Newey-West t统计量显著为负，反证语义判定为与预期方向相反；该结果不支持“无方向流动性/关注度效应”作为更简约的正向解释，但也未提供方向化假设成立的证据。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.days`、`challenge.coverage` · 适用范围：验证期动态中证500成分股，无方向成交金额变化率20日基准 · 边界限制：反证语义为竞争性检验，其显著为负仅说明无方向指标不具备正向预测力，不能据此推断方向化机制成立；两者均未通过正向门槛。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）本证据包仅覆盖验证期与动态中证500成分股，主项与竞争指标均未呈现正向显著预测力，因此无法在该样本内区分方向依赖假设与无方向流动性解释的相对优劣；结论受样本期、成分股动态调整与20日基准窗口设定约束。
  - 依据：`main.days`、`challenge.days`、`main.coverage`、`challenge.coverage` · 适用范围：验证期2020-01-16至2022-12-21 · 边界限制：未包含训练期或更长期样本，未做参数敏感性扫描，结论外推需谨慎。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）后续可在更长样本期与不同滚动基准窗口下，检验方向化与无方向成交金额变化率的IC差异是否稳健，并加入换手约束与成本敏感性分析，以区分方向依赖机制与短期反转/流动性噪声解释。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：后续研究设计 · 边界限制：属于研究建议，尚未执行；需预先设定检验阈值与多重检验校正。
