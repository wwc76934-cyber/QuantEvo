# 距中期最低收盘价涨幅（反弹幅度）的风格暴露与伪 Alpha 识别（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，当前收盘价相对过去中期（60至120日）最低收盘价的累计反弹幅度（close / rolling_min(close, N) - 1），请严格检验其在剥离传统动量、短期反转与波动率暴露后是真实独立 Alpha 还是已知风格组合的伪 Alpha，须给出风格吸收证据。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(hfq_close / rolling_min(hfq_close, 60) - 1)`
- **反证表达式**：`rank(ret(hfq_close, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 61 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -4.01% |
| `bt.beta` | 1.14510 |
| `bt.excess_0x` | -9.90% |
| `bt.excess_1x` | -12.12% |
| `bt.excess_2x` | -14.29% |
| `bt.ir` | -0.78890 |
| `bt.sharpe` | -0.14230 |
| `bt.turnover` | 9.65560 |
| `challenge.causal_high_vol_ic` | -0.05899 |
| `challenge.causal_low_vol_ic` | -0.00783 |
| `challenge.corr_log_float_mv` | 0.27540 |
| `challenge.corr_low_turn60` | -0.09740 |
| `challenge.corr_mom_230_20` | 0.30020 |
| `challenge.corr_ret5` | 0.23680 |
| `challenge.corr_rolling_beta60` | -0.01770 |
| `challenge.corr_vol10` | 0.19710 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.97520 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.44000 |
| `challenge.mean_ic` | -0.02046 |
| `challenge.nw_t10` | -1.32000 |
| `main.causal_high_vol_ic` | -0.06030 |
| `main.causal_low_vol_ic` | -0.04389 |
| `main.corr_log_float_mv` | 0.20800 |
| `main.corr_low_turn60` | -0.29050 |
| `main.corr_mom_230_20` | 0.18170 |
| `main.corr_ret5` | 0.37390 |
| `main.corr_rolling_beta60` | 0.25070 |
| `main.corr_vol10` | 0.47280 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.95180 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.03400 |
| `main.full_ic` | -0.00706 |
| `main.implied_turnover` | 8.17000 |
| `main.mean_ic` | -0.04794 |
| `main.nw_t10` | -3.54330 |
| `main.partial_ic` | -0.02781 |
| `main.partial_t` | -3.47700 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，收盘价相对过去60–120日最低收盘价的累计反弹幅度，在剔除中期动量、短期反转与波动率暴露后，仍可能包含独立于已知风格的中期修复/超跌回升信息，正向预测未来5日收益；若残差IC不显著或反证更强，则视为风格伪Alpha。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，60–120日滚动最低收盘价反弹幅度，未来5日收益预测 · 边界限制：该假设在本样本中未获支持：主项IC方向为负、残差IC不显著，程序化裁决为rejects，故假设应视为被证伪而非成立。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（收盘价相对过去60日最低收盘价的累计反弹幅度）在评估窗口内的平均秩相关为负，且Newey-West t统计量显著为负；分期（2023–2024与2025）方向均为负，未出现方向一致为正的情形。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：sealed_holdout评估窗口2023-01-09至2025-12-23，动态中证500成分股，717个交易日 · 边界限制：仅反映该样本窗口内的秩相关统计，不构成对总体或其它市场状态的推断；主项IC为负意味着与假设的正向预测方向相反。
- **[c3]**（置信度：`high`）在部分控制与完整控制传统风格暴露后，主项残差IC均为负且t统计量未达到正向显著门槛；完整控制残差IC的t统计量绝对值亦未达到显著门槛，说明剥离中期动量、短期反转与波动率后未观察到正向独立Alpha证据。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，部分控制与完整控制残差IC检验 · 边界限制：残差IC为负且不显著，不能据此断言存在反向Alpha；控制变量集合有限，未覆盖全部潜在风格因子。
- **[c4]**（置信度：`high`）回测层面，主项在0x、1x与2x交易成本下的超额收益均为负，信息比率与夏普比率均为负，且换手率处于较高水平；1x与2x成本下超额均为负的门禁未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`bt.ann_return`、`bt.beta` · 适用范围：回测边界内76次调仓，2023-01-13至2025-12-22执行，2025-12-31净值截止 · 边界限制：回测结果依赖成本假设与调仓规则；高换手会放大成本敏感性，但负超额在0x成本下已出现，不能仅归因于交易成本。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（60日收益率的秩）在增量语义下平均IC为负且t统计量不显著，语义裁决为unknown；同时主项与短期反转、波动率、中期动量等风格暴露存在明显相关性。综合看，主项更可能是已知风格组合的伪Alpha或方向相反的暴露，而非独立正向Alpha。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.corr_low_turn60`、`main.corr_rolling_beta60` · 适用范围：动态中证500成分股，主项与反证项的风格相关性及增量语义检验 · 边界限制：反证语义裁决为unknown而非显著为正，故不能声称反证已显著胜出；相关性为秩相关，不等同于因果吸收，风格吸收证据仅来自控制回归残差。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为rejects，历史七项门禁均未通过；主项平均IC、NW t、分期方向、部分/完整控制残差IC、1x与2x成本超额及反证参考项均未满足正向门槛，因此不能声称任何门禁通过或存在独立Alpha。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：E_T-1.0统一协议下的程序化门禁裁决 · 边界限制：门禁未通过仅说明当前证据不支持假设，不排除在其它样本、其它回看窗口或其它市场状态下存在条件性信号；反证语义与历史七门禁参考项严格分离，不可混用。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在不同回看窗口（如60–120日区间内多档）、不同成分股池与不同市场状态子样本上，检验该反弹幅度在更完整风格控制（含规模、流动性、beta与行业中性化）后的残差IC方向与显著性，并检验其与短期反转暴露的净增量信息。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.corr_low_turn60`、`main.corr_rolling_beta60`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：扩展样本与更完整风格控制下的再检验设计 · 边界限制：本论断为研究设计建议，不构成对当前样本结论的修正；需避免在同一sealed_holdout上反复调参导致过拟合。
