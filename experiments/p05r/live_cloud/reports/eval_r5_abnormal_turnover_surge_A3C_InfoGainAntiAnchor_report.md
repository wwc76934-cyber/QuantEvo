# 换手率相对自身中长期中枢的突发异动偏离（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期换手率相对自身长期常态中枢的异常放大（关注度突发冲击）或极度萎缩，在剥离静态低换手因子（low_turn60）与市值暴露后，是否仍对未来五日收益具有可交易的独立预测力？请设计区分“换手率静态水平”与“换手率突发异常”的反证，并严格评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(safe_div(turn, rolling_mean(turn, 60)) - 1, safe_div(rolling_std(turn, 60), rolling_mean(turn, 60))), 5))`
- **反证表达式**：`rank(-spearman_corr(turn, lag(hfq_close, 5) / hfq_close - 1, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 64 / 反证 65 / 联合 65 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.81% |
| `bt.beta` | 1.00020 |
| `bt.excess_0x` | -2.14% |
| `bt.excess_1x` | -6.79% |
| `bt.excess_2x` | -11.23% |
| `bt.ir` | -1.13610 |
| `bt.sharpe` | 0.08130 |
| `bt.turnover` | 18.79000 |
| `challenge.causal_high_vol_ic` | -0.02377 |
| `challenge.causal_low_vol_ic` | -0.02817 |
| `challenge.corr_log_float_mv` | 0.10070 |
| `challenge.corr_low_turn60` | -0.29940 |
| `challenge.corr_mom_230_20` | 0.11750 |
| `challenge.corr_ret5` | 0.06770 |
| `challenge.corr_rolling_beta60` | 0.21010 |
| `challenge.corr_vol10` | 0.23110 |
| `challenge.coverage` | 0.99310 |
| `challenge.daily_rank_autocorr` | 0.99180 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.05000 |
| `challenge.mean_ic` | -0.02709 |
| `challenge.nw_t10` | -2.40870 |
| `main.causal_high_vol_ic` | 0.04654 |
| `main.causal_low_vol_ic` | 0.00747 |
| `main.corr_log_float_mv` | -0.01760 |
| `main.corr_low_turn60` | -0.06210 |
| `main.corr_mom_230_20` | 0.04450 |
| `main.corr_ret5` | -0.16800 |
| `main.corr_rolling_beta60` | 0.03360 |
| `main.corr_vol10` | -0.24610 |
| `main.coverage` | 0.99310 |
| `main.daily_rank_autocorr` | 0.93820 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.48900 |
| `main.full_ic` | 0.00232 |
| `main.implied_turnover` | 17.71000 |
| `main.mean_ic` | 0.01712 |
| `main.nw_t10` | 2.86370 |
| `main.partial_ic` | 0.01671 |
| `main.partial_t` | 3.03700 |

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

- **[c1]**（置信度：`medium`）个股换手率相对自身60日常态的波动率归一化异常放大，在剥离静态低换手（low_turn60）与市值暴露后，仍可能包含独立的短期关注度冲击反转信息：异常放大越极端，未来5日收益越低；但需通过平滑与中性化降低换手和风格重叠。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.corr_low_turn60`、`main.corr_log_float_mv` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，5日预测期 · 边界限制：该假设的独立增量部分在完整控制下未获统计支持，且成本后超额为负，不能视为已验证的可交易假设。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且Newey-West t值显著为正，分期方向一致；部分控制残差IC为正且t值显著，但完整控制残差IC接近零且t值不显著，说明剥离静态低换手与市值等全部控制后独立增量大幅衰减。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，全样本评估窗口 · 边界限制：完整控制残差IC未达显著门槛，历史门禁第5项未通过；主项IC的显著性不能等同于独立增量显著性。
- **[c3]**（置信度：`high`）主项策略在0x、1x、2x交易成本下的超额收益均为负，且隐含换手与回测换手均处于较高水平，换手负担明显；反证信号平均秩相关为负且t值为负，与预期正方向相反，反证语义裁决为unknown。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：主项与反证信号的回测及成本评估 · 边界限制：程序化裁决为rejects，不能声称全部门禁通过；反证方向与预期相反，其语义裁决为unknown而非正向确认。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证信号（换手与近期收益的秩相关）平均IC为负且显著，与预期正方向相反，语义裁决为unknown；同时主项与波动率、近期收益及静态低换手存在一定相关性，提示主项预测力可能部分反映波动率/反转等风格重叠而非纯粹的换手突发异常信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：反证语义与风格重叠诊断 · 边界限制：反证语义裁决为unknown，不能据此断定主项机制被证伪；相关性为描述性诊断，不构成因果归因。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项完整控制残差IC不显著且成本后超额为负，程序化裁决为rejects；反证语义裁决为unknown，历史第7项对照参考未通过，因此当前证据不足以支持该信号作为可交易的独立预测因子。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：整体门禁与可交易性评估 · 边界限制：结论受评估窗口与样本分割限制，未覆盖其他市场状态或更长样本。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更严格的中性化与平滑方案下，检验换手突发异常在剥离波动率与反转暴露后的增量信息，并采用更低换手实现方式评估成本后超额是否转正。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`main.implied_turnover`、`bt.turnover` · 适用范围：后续研究设计 · 边界限制：属于待检验方向，当前证据不支持其有效性。
