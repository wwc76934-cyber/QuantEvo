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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，收盘价相对过去60–120日最低收盘价的累计反弹幅度，在剔除中期动量、短期反转与波动率暴露后，仍可能包含独立于已知风格的中期修复/超跌回升信息，正向预测未来5日收益；若残差IC不显著或反证更强，则视为风格伪Alpha。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，60–120日回看窗口，未来5日收益预测 · 边界限制：该假设为待检验命题，需以主项IC、全控制残差IC与反证语义共同裁决；当前程序化裁决为rejects，假设未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（收盘价相对滚动最低收盘价反弹幅度的秩）在评估窗口内的平均秩相关为负，且Newey-West t统计量显著为负；分期（2023–2024与2025）方向均为负，未呈现假设所预期的正向预测关系。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：sealed_holdout评估窗口，动态中证500成分股 · 边界限制：仅反映样本内观测到的秩相关方向与显著性，不构成对任何单一生成机制的因果归因。
- **[c3]**（置信度：`high`）在部分控制与完整控制风格暴露后，主项残差IC均为负且对应t统计量未达到正向显著门槛；完整控制残差IC的t统计量为负值，说明剥离传统动量、短期反转与波动率暴露后未出现正向独立Alpha证据。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，控制中期动量、短期反转与波动率暴露 · 边界限制：残差IC为负且不显著，不能据此断言存在反向独立Alpha；仅表明正向独立Alpha假设未获支持。
- **[c4]**（置信度：`high`）回测层面，主项在0x、1x与2x交易成本下的超额收益均为负，年化收益与信息比率、夏普比率均为负，换手率处于较高水平；成本上升进一步扩大负超额，未通过成本门禁。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`bt.beta` · 适用范围：动态中证500成分股回测，含0x/1x/2x成本情景 · 边界限制：回测结果受换手与成本假设影响；高换手意味着成本敏感性较强，但负超额方向在三种成本情景下一致。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（60日收益秩）的平均秩相关与NW t统计量均为负且不显著，反证语义裁决为unknown；结合主项与风格相关性结构，当前证据更支持“该信号为已知风格组合的伪Alpha或方向不符的暴露”，而非独立中期修复Alpha。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_mom_230_20`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_low_turn60`、`main.corr_log_float_mv` · 适用范围：反证语义与风格相关性结构 · 边界限制：反证语义为unknown而非显著正向，不能将反证结果当作独立机制证明；风格相关性仅刻画共变结构，不直接等同于因果吸收。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过；因此不能声称该信号通过全部检验或具备可交易的正向独立Alpha，结论应限定为“正向独立Alpha假设未获支持”。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：程序化门禁与历史门禁裁决 · 边界限制：门禁未通过不等于证明信号必然无效；可能受样本窗口、换手成本与风格控制设定影响，需在独立样本或替代构造下复核。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在独立样本与替代回看窗口（如60–120日不同N）下，检验反弹幅度构造的残差IC方向稳定性，并比较不同换手约束与成本情景下的净超额，以区分风格伪Alpha与方向不符的真实信息。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`bt.excess_1x`、`bt.excess_2x`、`main.daily_rank_autocorr` · 适用范围：独立样本与替代构造的后续检验 · 边界限制：需避免在同一评估窗口内重复调参；应预先设定窗口与成本情景，并保持反证语义与正向门禁分离。
