# 长上影线抛压假说 vs 无方向总振幅竞争解释（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期平均上影线占比（(high - emax(open, close)) / (high - low)）是否真正反映上方套牢盘抛压，还是仅仅等价于无方向高波动效应？请必须构造对称下影线占比或无方向振幅作为竞争反证并给出清晰判别。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 20))`
- **反证表达式**：`neutral(-rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 0.74% |
| `bt.beta` | 0.91260 |
| `bt.excess_0x` | -3.82% |
| `bt.excess_1x` | -7.77% |
| `bt.excess_2x` | -11.55% |
| `bt.ir` | -1.16960 |
| `bt.sharpe` | 0.03590 |
| `bt.turnover` | 16.18080 |
| `challenge.causal_high_vol_ic` | 0.00088 |
| `challenge.causal_low_vol_ic` | -0.01059 |
| `challenge.corr_log_float_mv` | 0.00360 |
| `challenge.corr_low_turn60` | -0.17950 |
| `challenge.corr_mom_230_20` | -0.02850 |
| `challenge.corr_ret5` | 0.02940 |
| `challenge.corr_rolling_beta60` | 0.17660 |
| `challenge.corr_vol10` | 0.23280 |
| `challenge.coverage` | 0.99320 |
| `challenge.daily_rank_autocorr` | 0.95250 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 10.96000 |
| `challenge.mean_ic` | -0.00776 |
| `challenge.nw_t10` | -1.34100 |
| `main.causal_high_vol_ic` | 0.01064 |
| `main.causal_low_vol_ic` | -0.00252 |
| `main.corr_log_float_mv` | -0.10150 |
| `main.corr_low_turn60` | 0.05360 |
| `main.corr_mom_230_20` | -0.10380 |
| `main.corr_ret5` | -0.04350 |
| `main.corr_rolling_beta60` | 0.00430 |
| `main.corr_vol10` | 0.02040 |
| `main.coverage` | 0.99320 |
| `main.daily_rank_autocorr` | 0.95060 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.34500 |
| `main.full_ic` | 0.00125 |
| `main.implied_turnover` | 11.46000 |
| `main.mean_ic` | 0.00073 |
| `main.nw_t10` | 0.15460 |
| `main.partial_ic` | 0.00331 |
| `main.partial_t` | 0.90900 |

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

- **[c1]**（置信度：`high`）若个股中期平均上影线占比反映个股层面上方套牢盘抛压而非行业共同高波动，则行业中性化后的上影线占比应保留负向预测力，且其预测力应强于对称下影线占比；若行业中性化后两者对称或消失，则上影线占比只是行业无方向波动代理。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，20日滚动窗口，行业中性化后 · 边界限制：该假设的判别依赖主项与对称下影线反证项的IC对比，以及控制变量后的残差IC；若两者均不显著，则无法区分“无效应”与“检验功效不足”。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（行业中性化后的中期平均上影线占比）在评估窗口内的平均秩相关IC接近于零且不显著，NW t(10)同样不显著；分期看，2023-2024与2025两个子期方向不一致且均不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，717个交易日，覆盖率约99% · 边界限制：IC接近零且不显著，不能据此断言真实效应严格为零，只能说明在当前样本与检验功效下未检测到稳定预测力。
- **[c3]**（置信度：`high`）在加入完整控制变量后，主项残差IC与残差t值均不显著；部分控制残差IC与t值亦不显著。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，完整控制变量集 · 边界限制：残差IC不显著仅表明在给定控制变量集下无增量预测力，不能排除控制变量集未覆盖的混杂因素。
- **[c4]**（置信度：`high`）主项策略在0x、1x与2x交易成本下的超额收益均为负，且随成本上升而恶化；换手率处于较高水平，隐含换手率亦较高。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，76次调仓 · 边界限制：回测结果依赖调仓频率、成本假设与执行边界设定；负超额不能单独区分信号无效与交易成本侵蚀。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）对称下影线占比作为竞争反证项，其平均秩相关IC为负且NW t(10)为负但不显著，语义裁决为unknown；该反证项并未提供“上影线占比等价于无方向高波动”的显著证据，也未提供上影线占比具有独立方向性抛压的显著证据。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，对称下影线占比反证项 · 边界限制：反证项语义裁决为unknown，意味着当前证据不足以在“无方向高波动代理”与“方向性抛压”之间做出明确判别；反证项自身不显著也削弱了其作为对照的判别力。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过；因此不能声称主项通过任何正向检验，也不能声称上影线占比已被证实反映上方套牢盘抛压。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，程序化门禁裁决 · 边界限制：门禁未通过可能源于信号本身无效，也可能源于检验设计、样本窗口或控制变量设定；需在独立样本或替代构造下复核。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续检验应在独立样本外窗口与替代行业中性化方案下，同时比较上影线占比、对称下影线占比与无方向振幅三者的增量IC，并报告三者两两差异的显著性，以明确判别方向性抛压与无方向波动代理。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.full_ic`、`main.partial_ic`、`challenge.corr_vol10`、`main.corr_vol10` · 适用范围：动态中证500成分股，样本外窗口与替代中性化方案 · 边界限制：该检验为设计建议，尚未执行；其判别力取决于样本外窗口长度与三者相关性结构。
