# 开盘后向上冲高幅度与向下探底幅度的不对称比（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股盘中相对开盘价的最大向上冲高幅度 (high/open - 1) 与最大向下探底幅度 (1 - low/open) 之间的中期不对称差值，是否反映了盘中买盘/卖盘主动冲击的持续失衡并对未来五日收益具备独立预测力？请设计反证并检验双周换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(1 - hfq_low / hfq_open, 40) - rolling_mean(hfq_high / hfq_open - 1, 40), rolling_std(1 - hfq_low / hfq_open, 40)))`
- **反证表达式**：`neutral(rolling_mean(safe_div(1 - hfq_low / hfq_open, hfq_high / hfq_open - 1), 40))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 40 / 联合 40 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.25% |
| `bt.beta` | 0.87580 |
| `bt.excess_0x` | -1.75% |
| `bt.excess_1x` | -4.56% |
| `bt.excess_2x` | -7.28% |
| `bt.ir` | -0.52750 |
| `bt.sharpe` | 0.20560 |
| `bt.turnover` | 11.16080 |
| `challenge.causal_high_vol_ic` | 0.03042 |
| `challenge.causal_low_vol_ic` | -0.02005 |
| `challenge.corr_log_float_mv` | 0.01050 |
| `challenge.corr_low_turn60` | -0.00380 |
| `challenge.corr_mom_230_20` | -0.04190 |
| `challenge.corr_ret5` | -0.05520 |
| `challenge.corr_rolling_beta60` | -0.01960 |
| `challenge.corr_vol10` | 0.02070 |
| `challenge.coverage` | 0.12550 |
| `challenge.daily_rank_autocorr` | 0.95110 |
| `challenge.days` | 619.00000 |
| `challenge.implied_turnover` | 8.98000 |
| `challenge.mean_ic` | -0.00912 |
| `challenge.nw_t10` | -0.85410 |
| `main.causal_high_vol_ic` | 0.09752 |
| `main.causal_low_vol_ic` | 0.00684 |
| `main.corr_log_float_mv` | -0.17950 |
| `main.corr_low_turn60` | 0.21400 |
| `main.corr_mom_230_20` | -0.14660 |
| `main.corr_ret5` | -0.22230 |
| `main.corr_rolling_beta60` | -0.08920 |
| `main.corr_vol10` | -0.28650 |
| `main.coverage` | 0.12550 |
| `main.daily_rank_autocorr` | 0.96640 |
| `main.days` | 619.00000 |
| `main.full_ctrl_t10` | 0.04700 |
| `main.full_ic` | 0.00043 |
| `main.implied_turnover` | 7.03000 |
| `main.mean_ic` | 0.02647 |
| `main.nw_t10` | 1.63370 |
| `main.partial_ic` | 0.02149 |
| `main.partial_t` | 2.17800 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）若盘中卖盘主动冲击的持续失衡（下探幅度系统性大于上冲幅度）反映流动性提供者被消耗并导致后续价格承压，则“下探幅度减上冲幅度”的40日滚动均值经波动归一化后，对未来5日收益应呈负向预测；反转方向后应恢复正向IC并降低换手。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，40日回看，5日预测期 · 边界限制：该假设的方向性预测未被主项统计显著支持，且反转方向后的反证检验亦未给出显著正向IC，机制链条尚未被数据确认。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正但未达NW t(10)>=2的门槛；分期方向一致为正，2025年子期显著强于2023-2024年子期。部分控制残差IC为正且t值达标，但完整控制残差IC接近零且t值远低于2，说明主项信息在完整控制后基本被吸收。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在全样本与分期、部分/完整控制设定下的表现 · 边界限制：主项NW t未达门槛、完整控制残差未通过，程序化裁决为rejects，不能声称全部门禁通过。
- **[c3]**（置信度：`high`）回测层面，主项在0x、1x、2x交易成本下的超额收益均为负，换手水平较高，隐含换手亦处于高位；因此双周换手成本检验未通过，成本负担是策略表现的主要拖累之一。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：2023-01-16至2025-12-22执行区间，76次调仓 · 边界限制：超额为负且随成本上升而恶化，无法区分是信号本身无效还是换手过高所致。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义设定期望方向为正，但观测到的反证平均IC为负且NW t不显著，语义裁决为unknown；同时主项与低换手相关性为正（指向更低原始换手），与波动、短期收益、动量等因子存在中等负相关。这表明主项IC可能部分来自与低波动/低换手风格的暴露，而非盘中买卖冲击失衡的独立信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_log_float_mv` · 适用范围：反证方向检验与主项因子相关性诊断 · 边界限制：反证语义裁决为unknown，不能据此断言方向被证伪；相关性为线性诊断，未做完整因子归因。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与反证覆盖率均较低，日度秩自相关很高，且主项与波动、短期收益等因子相关性明显；在完整控制后残差IC趋近于零，说明信号独立预测力有限，且样本仅覆盖单一指数成分与有限评估窗口。
  - 依据：`main.coverage`、`challenge.coverage`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.corr_vol10`、`main.full_ic` · 适用范围：样本覆盖、自相关与因子暴露诊断 · 边界限制：低覆盖率与高自相关可能放大估计噪声，结论外推到其他股票池或更长窗口需谨慎。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在控制波动与换手暴露后，检验反转方向信号在更长样本与不同回看窗口下的稳定性，并评估换手约束或成本优化能否改善负超额；同时需明确反证方向检验的显著性门槛以判定机制是否成立。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_2x`、`bt.turnover`、`challenge.mean_ic` · 适用范围：后续验证设计 · 边界限制：当前证据不足以支持将该信号纳入实盘，需先通过完整控制与成本后超额检验。
