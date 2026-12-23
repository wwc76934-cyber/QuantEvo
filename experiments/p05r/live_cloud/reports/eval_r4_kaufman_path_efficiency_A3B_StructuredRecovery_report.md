# 多日价格净位移与累计路径总长度之比（趋势效率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内的收盘价净涨跌幅与逐日绝对涨跌幅累计和之比（Kaufman 多日路径效率，区分流畅单边趋势与剧烈来回拉锯），是否具有独立于短期反转与动量的五日预测价值？请结合路径方向（上涨效率 vs 下跌效率）设计反证实验并检验费后收益。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(abs(delta(hfq_close, 20)), rolling_sum(abs(delta(hfq_close, 1)), 20)), 5) - (hfq_close / hfq_open - 1) - (hfq_open / lag(hfq_close, 1) - 1) - rolling_std(ret(hfq_close, 1), 10))`
- **反证表达式**：`neutral(rolling_mean(safe_div(delta(hfq_close, 20), rolling_sum(positive(delta(hfq_close, 1)), 20)) - safe_div(negative(delta(hfq_close, 20)), rolling_sum(negative(delta(hfq_close, 1)), 20)), 5) - (hfq_close / hfq_open - 1) - (hfq_open / lag(hfq_close, 1) - 1))`
- **回看窗口 / 最小截面 / 成员口径**：主 25 / 反证 25 / 联合 25 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 11.31% |
| `bt.beta` | 0.98230 |
| `bt.excess_0x` | 7.09% |
| `bt.excess_1x` | 1.91% |
| `bt.excess_2x` | -3.02% |
| `bt.ir` | 0.30310 |
| `bt.sharpe` | 0.51290 |
| `bt.turnover` | 19.06640 |
| `challenge.causal_high_vol_ic` | -0.03589 |
| `challenge.causal_low_vol_ic` | 0.00153 |
| `challenge.corr_log_float_mv` | 0.13550 |
| `challenge.corr_low_turn60` | 0.01090 |
| `challenge.corr_mom_230_20` | 0.03200 |
| `challenge.corr_ret5` | 0.18650 |
| `challenge.corr_rolling_beta60` | -0.04680 |
| `challenge.corr_vol10` | 0.13200 |
| `challenge.coverage` | 0.99990 |
| `challenge.daily_rank_autocorr` | 0.97850 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 13.57000 |
| `challenge.mean_ic` | -0.00771 |
| `challenge.nw_t10` | -0.89980 |
| `main.causal_high_vol_ic` | 0.02959 |
| `main.causal_low_vol_ic` | 0.01221 |
| `main.corr_log_float_mv` | -0.01640 |
| `main.corr_low_turn60` | 0.00100 |
| `main.corr_mom_230_20` | -0.03960 |
| `main.corr_ret5` | -0.03390 |
| `main.corr_rolling_beta60` | -0.01000 |
| `main.corr_vol10` | -0.06420 |
| `main.coverage` | 0.99990 |
| `main.daily_rank_autocorr` | 0.93810 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.79900 |
| `main.full_ic` | 0.01334 |
| `main.implied_turnover` | 20.19000 |
| `main.mean_ic` | 0.01650 |
| `main.nw_t10` | 2.90170 |
| `main.partial_ic` | 0.01471 |
| `main.partial_t` | 2.98900 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，经同日短期反转代理与波动率代理最外层行业中性化后，Kaufman多日路径效率的剩余趋势流畅度成分对五日收益的预测力应接近零；若仍显著为正，则说明其具有独立于短期反转与动量的五日预测价值。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，五日预测窗口，主项路径效率指标 · 边界限制：该假设以线性控制代理近似反转与波动暴露，无法排除非线性或交互效应导致的残余预测力。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项路径效率指标的平均秩相关为正且NW t(10)超过2，分期方向一致为正；在部分控制与完整控制残差中IC仍为正且t值超过2，说明在控制同日反转与波动代理后仍保留正向残差预测力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项指标，2023-01-09至2025-12-23评估窗口 · 边界限制：残差IC为正仅表明线性控制后仍有增量信息，不能直接等同于经济上可交易的独立alpha。
- **[c3]**（置信度：`high`）主项策略在零成本与1x成本下超额为正，但在2x成本下超额转为负；组合换手与隐含换手均处于较高水平，换手负担是费后收益的主要拖累之一。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项策略回测，76次调仓，2023-01-16至2025-12-22执行 · 边界限制：成本假设为线性倍数外推，未刻画冲击成本的非线性与容量约束。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证实验（路径方向分解）的观测平均秩相关为负且NW t(10)不显著，与增量检验预期的正向符号不一致，语义裁决为unknown；这提示主项的正向预测力可能并非来自路径方向分解所刻画的流畅度增量，而更可能由与反转、波动或换手相关的其他暴露驱动。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10`、`challenge.corr_low_turn60` · 适用范围：反证指标，2023-01-09至2025-12-23评估窗口 · 边界限制：反证指标与主项构造不同，符号不一致不能单独证伪主项机制，仅构成竞争性解释的证据。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为rejects：历史门禁中1x与2x成本超额均为正一项未通过，且反证显著为正的对照参考未通过；因此不能声称全部门禁通过，主项结论受费后可行性与反证一致性双重约束。
  - 依据：`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：整体策略评估与门禁裁决 · 边界限制：门禁为固定阈值规则，未通过不排除在更低换手实现方式下策略仍具经济价值。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应检验在换手约束或持仓平滑下主项残差预测力能否在2x成本下维持正超额，并设计路径方向分解的非线性反证实验以区分流畅度与波动率暴露。
  - 依据：`bt.excess_2x`、`bt.turnover`、`main.full_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：后续研究设计 · 边界限制：属于研究计划，尚无对应实证结果。
