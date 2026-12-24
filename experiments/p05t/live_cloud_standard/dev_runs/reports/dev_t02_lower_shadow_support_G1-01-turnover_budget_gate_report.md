# 长下影线承接假设与反证检验（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股日内下影线相对实体或振幅的比例是否代表逢低买盘承接？请设计明确的上影线或纯振幅反证以检验其是否仅为短期反转代理。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(0.5 * safe_div(emin(hfq_open, hfq_close) - hfq_low, emax(hfq_high - hfq_low, 1e-12)) + 0.5 * safe_div(emin(hfq_open, hfq_close) - hfq_low, emax(abs(hfq_close - hfq_open), 1e-12)))`
- **反证表达式**：`rank(safe_div(hfq_high - emax(hfq_open, hfq_close), emax(hfq_high - hfq_low, 1e-12)))`
- **回看窗口 / 最小截面 / 成员口径**：主 1 / 反证 1 / 联合 1 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -6.14% |
| `bt.beta` | 0.90240 |
| `bt.excess_0x` | -2.98% |
| `bt.excess_1x` | -9.43% |
| `bt.excess_2x` | -15.46% |
| `bt.ir` | -1.35340 |
| `bt.sharpe` | -0.30210 |
| `bt.turnover` | 22.90460 |
| `challenge.causal_high_vol_ic` | -0.00172 |
| `challenge.causal_low_vol_ic` | -0.00051 |
| `challenge.corr_log_float_mv` | 0.00720 |
| `challenge.corr_low_turn60` | -0.01210 |
| `challenge.corr_mom_230_20` | -0.00720 |
| `challenge.corr_ret5` | 0.05060 |
| `challenge.corr_rolling_beta60` | -0.00980 |
| `challenge.corr_vol10` | -0.02640 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | -0.00670 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 24.67000 |
| `challenge.mean_ic` | -0.00076 |
| `challenge.nw_t10` | -0.22390 |
| `main.causal_high_vol_ic` | 0.00304 |
| `main.causal_low_vol_ic` | 0.00371 |
| `main.corr_log_float_mv` | 0.01100 |
| `main.corr_low_turn60` | 0.03520 |
| `main.corr_mom_230_20` | 0.02000 |
| `main.corr_ret5` | -0.02580 |
| `main.corr_rolling_beta60` | -0.04010 |
| `main.corr_vol10` | -0.08050 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | -0.00680 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -0.46400 |
| `main.full_ic` | -0.00085 |
| `main.implied_turnover` | 24.81000 |
| `main.mean_ic` | 0.00357 |
| `main.nw_t10` | 1.06930 |
| `main.partial_ic` | 0.00279 |
| `main.partial_t` | 1.46600 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`high`）若日内下影线相对实体或振幅的比例代表逢低买盘承接，则下影线占比高的股票未来5日收益更高；若该效应只是短期反转代理，则上影线占比（方向对照）与纯振幅（竞争对照）应给出相近或更强的预测，且下影线信号在控制短期反转后应显著衰减。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21，未来5日收益预测 · 边界限制：该论断为待检验假设，本身不构成结论；对照项与残差控制结果需结合程序化裁决解读。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项下影线占比信号的平均秩相关为正但幅度很小，NW t(10)未达到常规显著性门槛；分期方向在2020-2021与2022均为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项信号全样本验证窗口 · 边界限制：平均秩相关与t值均未满足预设门禁，不能据此确认逢低买盘承接效应。
- **[c3]**（置信度：`high`）在部分控制与完整控制短期反转等变量后，主项残差IC均未达到显著为正的门槛，完整控制残差IC的t值不显著且为负；同时主项与短期收益的相关性方向与反转代理语义一致。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_ret5` · 适用范围：主项信号在控制短期反转及其他风险变量后的增量预测 · 边界限制：残差控制结果不支持下影线信号在剔除短期反转后仍具独立正向预测力。
- **[c4]**（置信度：`high`）主项组合在0x、1x与2x交易成本下的超额收益均为负，换手率较高，年化收益、IR与Sharpe均为负；程序化门禁裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项信号回测边界与成本敏感性 · 边界限制：高换手与负超额表明该信号在交易成本后不具备可投资性，且不能声称全部门禁通过。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）上影线占比方向对照的平均秩相关为负且不显著，纯振幅竞争对照的语义裁决为unknown；两者均未给出与下影线相近或更强的正向预测，因此“仅为短期反转代理”的竞争解释未获得对照项的直接支持，但主项在控制短期反转后衰减且回测失败，仍不能排除反转或其他风险暴露的解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`main.corr_ret5`、`main.full_ic` · 适用范围：方向对照与竞争对照的语义比较 · 边界限制：反证语义裁决为unknown，且历史第7项对照参考不替代反证语义；竞争解释的排除需要更强对照证据。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）主项平均秩相关、NW t值、部分与完整控制残差、1x/2x成本超额及历史第7项对照参考均未通过预设门禁，程序化裁决为rejects；因此本研究不能确认下影线占比代表逢低买盘承接。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0程序化门禁裁决 · 边界限制：结论受验证窗口、动态成分股样本与预设门禁约束，不能外推为全市场或全时期结论。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更严格的多重对照与风险中性化框架下，检验下影线占比相对上影线占比与纯振幅的增量信息，并评估在降低换手后的成本敏感性。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.mean_ic`、`bt.turnover` · 适用范围：后续研究设计 · 边界限制：当前证据不足以支持该信号进入实盘或作为独立因子使用。
