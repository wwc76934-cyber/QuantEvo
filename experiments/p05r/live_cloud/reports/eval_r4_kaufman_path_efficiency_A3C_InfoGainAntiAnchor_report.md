# 多日价格净位移与累计路径总长度之比（趋势效率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内的收盘价净涨跌幅与逐日绝对涨跌幅累计和之比（Kaufman 多日路径效率，区分流畅单边趋势与剧烈来回拉锯），是否具有独立于短期反转与动量的五日预测价值？请结合路径方向（上涨效率 vs 下跌效率）设计反证实验并检验费后收益。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`ts_rank(safe_div(delta(hfq_close, 60), rolling_sum(abs(delta(hfq_close, 1)), 60)), 120) / rolling_std(ret(hfq_close, 1), 60)`
- **反证表达式**：`ts_rank(safe_div(emax(-delta(hfq_close, 60), 0), rolling_sum(abs(delta(hfq_close, 1)), 60)), 120) / rolling_std(ret(hfq_close, 1), 60)`
- **回看窗口 / 最小截面 / 成员口径**：主 180 / 反证 180 / 联合 180 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.78% |
| `bt.beta` | 0.65870 |
| `bt.excess_0x` | -0.56% |
| `bt.excess_1x` | -3.16% |
| `bt.excess_2x` | -5.69% |
| `bt.ir` | -0.33720 |
| `bt.sharpe` | 0.33960 |
| `bt.turnover` | 10.19650 |
| `challenge.causal_high_vol_ic` | 0.02920 |
| `challenge.causal_low_vol_ic` | 0.05251 |
| `challenge.corr_log_float_mv` | -0.03240 |
| `challenge.corr_low_turn60` | 0.37500 |
| `challenge.corr_mom_230_20` | 0.01770 |
| `challenge.corr_ret5` | -0.13290 |
| `challenge.corr_rolling_beta60` | -0.36380 |
| `challenge.corr_vol10` | -0.45280 |
| `challenge.coverage` | 0.99950 |
| `challenge.daily_rank_autocorr` | 0.94940 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 6.71000 |
| `challenge.mean_ic` | 0.04675 |
| `challenge.nw_t10` | 3.43140 |
| `main.causal_high_vol_ic` | -0.03927 |
| `main.causal_low_vol_ic` | 0.03110 |
| `main.corr_log_float_mv` | -0.01670 |
| `main.corr_low_turn60` | 0.28160 |
| `main.corr_mom_230_20` | -0.16270 |
| `main.corr_ret5` | 0.23630 |
| `main.corr_rolling_beta60` | -0.27300 |
| `main.corr_vol10` | -0.22790 |
| `main.coverage` | 0.99950 |
| `main.daily_rank_autocorr` | 0.95590 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.40200 |
| `main.full_ic` | 0.00862 |
| `main.implied_turnover` | 7.03000 |
| `main.mean_ic` | 0.01373 |
| `main.nw_t10` | 1.03740 |
| `main.partial_ic` | 0.01268 |
| `main.partial_t` | 1.80000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，经波动率归一化后的60日Kaufman路径效率（净涨跌/逐日绝对涨跌累计和）能够区分流畅单边趋势与剧烈拉锯，并预期流畅上涨效率对应未来5日更高收益、流畅下跌效率对应更低收益，且该信息独立于5日反转与20日动量。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，60日路径效率，5日预测窗口，2023-01至2025-12评估窗口 · 边界限制：该假设的方向性预期尚未被主项与全控制残差结果支持，需结合反证实验与分期稳定性进一步检验。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项路径效率的平均秩相关为正但幅度有限，Newey-West t统计量未达到常规显著性门槛；在控制短期反转与动量后，部分控制残差IC仍为正但t值不足，完整控制残差IC虽为正且t值更低，均未达到显著性要求；分期看2023-2024为正、2025转为负，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在sealed_holdout评估窗口的秩相关与残差IC统计 · 边界限制：主项平均秩相关虽为正，但统计显著性与分期方向一致性均不满足，不能据此认定存在稳定的独立预测价值。
- **[c3]**（置信度：`high`）主项策略在零成本、1倍与2倍交易成本下的超额收益均为负，且换手负担较高（实现换手与隐含换手均处于较高水平），费后表现进一步恶化；年化收益为正但信息比率与夏普比率偏低，超额为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe`、`bt.ann_return` · 适用范围：主项策略回测（76次调仓，2023-01至2025-12） · 边界限制：高换手使成本敏感性显著，零成本下超额已为负，说明信号本身在扣费前也未产生正向超额。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证实验（方向翻转后的下跌效率构造）的观测平均秩相关为正且Newey-West t统计量显著，与反证语义预期的负号方向相反（semantic_verdict=opposed）；这表明原信号的方向性解释未获反证支持，原主项信号更可能只是短期反转或换手/波动率暴露的镜像，而非独立的路径效率信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_vol10` · 适用范围：反证实验方向语义与主项相关性结构 · 边界限制：反证语义判定与历史7门参考项相互独立，不能以历史对照项显著为正替代反证方向结论；相关性结构仅提示竞争性解释，未做因果识别。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t值、分期方向一致性、部分与完整控制残差显著性、以及1倍与2倍成本下超额为正等多项门槛未通过；同时主项与短期反转、低换手、波动率等因子存在不可忽略的相关性，信号独立性与稳健性均受限。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_mom_230_20` · 适用范围：门禁裁决与因子相关性诊断 · 边界限制：裁决为rejects，不可声称全部通过；结论仅适用于当前样本窗口与构造方式，换手与波动率暴露可能随市场状态变化。
