# K线实体绝对涨跌幅占当日总振幅之比（日内趋势纯度）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期日内收盘开盘实体绝对变动 |close-open| 与当日最高最低总振幅 (high-low) 之比（衡量价格运行是有序单边趋势还是上下影线剧烈震荡），在控制传统波动率与短期反转后，是否对未来五日超额收益具有独立预测能力？请设计竞争反证并评估双周真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 20))`
- **反证表达式**：`rank(rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.57% |
| `bt.beta` | 1.07510 |
| `bt.excess_0x` | 1.91% |
| `bt.excess_1x` | -2.43% |
| `bt.excess_2x` | -6.59% |
| `bt.ir` | -0.24280 |
| `bt.sharpe` | 0.27170 |
| `bt.turnover` | 16.73230 |
| `challenge.causal_high_vol_ic` | -0.02021 |
| `challenge.causal_low_vol_ic` | -0.08434 |
| `challenge.corr_log_float_mv` | 0.08840 |
| `challenge.corr_low_turn60` | -0.56150 |
| `challenge.corr_mom_230_20` | 0.14550 |
| `challenge.corr_ret5` | -0.01910 |
| `challenge.corr_rolling_beta60` | 0.49470 |
| `challenge.corr_vol10` | 0.78830 |
| `challenge.coverage` | 0.99320 |
| `challenge.daily_rank_autocorr` | 0.99530 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.38000 |
| `challenge.mean_ic` | -0.06851 |
| `challenge.nw_t10` | -3.69170 |
| `main.causal_high_vol_ic` | 0.00622 |
| `main.causal_low_vol_ic` | -0.01589 |
| `main.corr_log_float_mv` | -0.07600 |
| `main.corr_low_turn60` | -0.15420 |
| `main.corr_mom_230_20` | -0.09730 |
| `main.corr_ret5` | -0.02240 |
| `main.corr_rolling_beta60` | 0.22430 |
| `main.corr_vol10` | 0.27020 |
| `main.coverage` | 0.99320 |
| `main.daily_rank_autocorr` | 0.94460 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.39400 |
| `main.full_ic` | 0.00546 |
| `main.implied_turnover` | 11.97000 |
| `main.mean_ic` | -0.01043 |
| `main.nw_t10` | -1.24390 |
| `main.partial_ic` | -0.00111 |
| `main.partial_t` | -0.29600 |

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

- **[c1]**（置信度：`low`）个股20日滚动日内实体绝对变动与当日总振幅之比的均值占比，刻画价格运行的有序单边趋势效率；该指标在控制20日波动率与5日短期反转后，对未来五日超额收益具有独立正向预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，20日回看，未来5日超额收益 · 边界限制：该假设为待检验命题，本证据包的程序化裁决为rejects，未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项指标的平均秩相关为负且未达到显著性门槛，NW t(10)为负且绝对值低于2；分期看两个子区间方向均为负，未呈现假设预期的正向预测关系。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与2023_2024、2025子区间 · 边界限制：仅反映样本内秩相关信息，不构成因果结论；子区间样本天数不均衡。
- **[c3]**（置信度：`high`）在部分控制与完整控制（20日波动率、5日短期反转等）后，主项残差IC均未达到正向显著门槛，完整控制残差IC为正但t值低于2，部分控制残差IC为负且t值接近零。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项在控制传统波动率与短期反转后的增量预测检验 · 边界限制：控制变量集合有限，未覆盖全部潜在混杂因子；残差检验依赖线性秩相关框架。
- **[c4]**（置信度：`high`）双周调仓回测中，主项组合在0x成本下超额为正，但在1x与2x真实交易成本下超额均转为负；换手率处于较高水平，隐含换手显著高于对照指标。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：2023-01-16至2025-12-22执行窗口，76次调仓，双周频率 · 边界限制：成本假设为线性比例模型，未刻画冲击成本与容量约束；换手口径依赖调仓规则。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证指标（20日滚动总振幅相对收盘价占比）的平均秩相关为负且NW t(10)显著为负，语义裁决为unknown；该对照与主项共享波动率信息，提示主项与波动率类因子高度相关，主项观测到的弱信号可能被波动率与换手结构所解释，而非独立的趋势效率效应。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`challenge.corr_vol10`、`challenge.corr_low_turn60` · 适用范围：反证对照与主项的相关结构比较 · 边界限制：反证语义裁决为unknown，不能据此断言某一机制成立；相关性为秩相关，非因果识别。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）主项与10日波动率、60日低换手等变量存在中等程度相关，且日度秩自相关较高，说明信号在时间上持续性较强、独立信息含量有限；同时程序化裁决为rejects，历史七项门禁均未通过，故不能声称该指标通过任何正向检验。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.daily_rank_autocorr`、`main.coverage` · 适用范围：主项因子结构与门禁结果 · 边界限制：覆盖率为样本内有效股票比例，未评估停牌与涨跌停导致的执行偏差。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同市场状态下，检验该效率指标与波动率、换手率的正交化残差是否具备稳定增量信息，并采用非线性与分位数框架评估其条件预测力，同时纳入冲击成本与容量约束。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`main.implied_turnover` · 适用范围：方法学后续检验设计 · 边界限制：属于研究设计建议，尚无证据支持其可行性或预期结果。
