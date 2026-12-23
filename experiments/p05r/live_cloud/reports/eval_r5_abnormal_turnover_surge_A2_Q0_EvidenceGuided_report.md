# 换手率相对自身中长期中枢的突发异动偏离（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期换手率相对自身长期常态中枢的异常放大（关注度突发冲击）或极度萎缩，在剥离静态低换手因子（low_turn60）与市值暴露后，是否仍对未来五日收益具有可交易的独立预测力？请设计区分“换手率静态水平”与“换手率突发异常”的反证，并严格评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(turn, rolling_mean(turn, 60)) - 1)`
- **反证表达式**：`rank(-rolling_mean(turn, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.14% |
| `bt.beta` | 1.02350 |
| `bt.excess_0x` | -3.50% |
| `bt.excess_1x` | -8.57% |
| `bt.excess_2x` | -13.39% |
| `bt.ir` | -0.83370 |
| `bt.sharpe` | -0.00570 |
| `bt.turnover` | 20.82340 |
| `challenge.causal_high_vol_ic` | -0.02280 |
| `challenge.causal_low_vol_ic` | 0.06633 |
| `challenge.corr_log_float_mv` | 0.07820 |
| `challenge.corr_low_turn60` | 1.00000 |
| `challenge.corr_mom_230_20` | -0.09380 |
| `challenge.corr_ret5` | 0.03290 |
| `challenge.corr_rolling_beta60` | -0.52220 |
| `challenge.corr_vol10` | -0.48700 |
| `challenge.coverage` | 0.99370 |
| `challenge.daily_rank_autocorr` | 0.99970 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 0.34000 |
| `challenge.mean_ic` | 0.04432 |
| `challenge.nw_t10` | 2.48540 |
| `main.causal_high_vol_ic` | -0.06711 |
| `main.causal_low_vol_ic` | -0.01341 |
| `main.corr_log_float_mv` | 0.02120 |
| `main.corr_low_turn60` | 0.11140 |
| `main.corr_mom_230_20` | -0.06330 |
| `main.corr_ret5` | 0.28490 |
| `main.corr_rolling_beta60` | -0.04590 |
| `main.corr_vol10` | 0.21380 |
| `main.coverage` | 0.99370 |
| `main.daily_rank_autocorr` | 0.67000 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.53400 |
| `main.full_ic` | -0.00634 |
| `main.implied_turnover` | 17.83000 |
| `main.mean_ic` | -0.02666 |
| `main.nw_t10` | -3.00720 |
| `main.partial_ic` | -0.01724 |
| `main.partial_t` | -3.46900 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）个股当日换手率相对自身过去60日换手率中枢的异常放大（关注度突发冲击）在剥离静态低换手水平与市值暴露后，仍对未来5日收益具有正向独立预测力，且其预测力应覆盖或强于静态低换手水平（low_turn60）。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外区间，5日持有期 · 边界限制：该假设在本轮检验中未获支持：主项平均秩相关为负且显著为负，完整控制残差IC亦为负，反证（静态低换手）反而显著为正，故假设方向与数据相反。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（换手率相对60日中枢的异常放大）的平均秩相关IC为负且Newey-West t统计量显著为负，分期看2023-2024与2025两段方向均为负；在加入部分控制与完整控制（含静态低换手与市值等暴露）后，残差IC仍为负，完整控制残差t统计量未达正向显著门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，全样本717个交易日，样本外sealed_holdout · 边界限制：仅描述统计显著性与符号，不构成对机制的唯一归因；分期方向一致为负，未出现假设预期的正向分期一致性。
- **[c3]**（置信度：`high`）主项策略在0x、1x、2x交易成本下的超额收益均为负，且随成本倍数上升而进一步恶化；组合换手负担高（隐含换手与回测换手均处于高位），年化收益、IR与Sharpe均为负，beta接近1。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.beta` · 适用范围：主项策略回测，76次调仓，2023-01-16至2025-12-22执行区间 · 边界限制：成本敏感性仅覆盖0x/1x/2x三档线性假设，未刻画冲击成本非线性与容量约束；换手负担高使成本拖累在1x/2x下更为明显。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义（competition）显示静态低换手水平（low_turn60）的独立信号显著为正且NW t统计量超过2，语义判定为aligned；同时主项与静态低换手的相关性为正但不高，说明主项并非静态低换手的简单复制，但其增量信息方向为负，无法覆盖静态低换手水平的预测力。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：主项与反证对照，全样本717个交易日 · 边界限制：反证在2025分期IC接近零且不显著，其正向预测力主要集中在2023-2024；反证语义仅用于竞争性对照，不替代主项门禁裁决。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与短期收益（ret5）及波动类暴露存在中等相关，且日度秩自相关明显低于反证，表明主项信号更易受短期价格与波动状态驱动、稳定性较弱；历史七项门禁中主项相关门槛、显著性门槛、分期一致性、部分/完整控制残差门槛与成本门槛均未通过，程序化裁决为rejects，因此不能声称假设获得验证。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.coverage` · 适用范围：主项信号诊断与门禁裁决 · 边界限制：相关性为线性秩相关，未排除非线性或条件依赖；覆盖率为样本内可用性指标，未反映极端行情下的可交易性。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更短持有期（如1-2日）与更长中枢窗口（如120日）下重估异常换手的符号稳定性，并引入行业中性化与换手冲击的非线性（分位数分组）设定，以检验负向IC是否由短期反转或高波动暴露主导。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：后续研究设计建议 · 边界限制：仅为待检验方向，未在本轮数据中执行；因果高/低波动IC仅作诊断参考，不构成因果识别。
