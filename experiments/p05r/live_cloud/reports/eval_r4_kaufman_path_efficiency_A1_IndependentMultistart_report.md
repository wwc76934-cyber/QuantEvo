# 多日价格净位移与累计路径总长度之比（趋势效率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内的收盘价净涨跌幅与逐日绝对涨跌幅累计和之比（Kaufman 多日路径效率，区分流畅单边趋势与剧烈来回拉锯），是否具有独立于短期反转与动量的五日预测价值？请结合路径方向（上涨效率 vs 下跌效率）设计反证实验并检验费后收益。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_sum(positive(delta(hfq_close, 1)), 20), rolling_sum(abs(delta(hfq_close, 1)), 20)) - safe_div(rolling_sum(negative(delta(hfq_close, 1)), 20), rolling_sum(abs(delta(hfq_close, 1)), 20)) * (ts_rank(safe_div(abs(delta(hfq_close, 20)), rolling_sum(abs(delta(hfq_close, 1)), 20)), 20) - 0.5) * safe_div(volume, rolling_mean(volume, 20)))`
- **反证表达式**：`rank(safe_div(abs(delta(hfq_close, 20)), rolling_sum(abs(delta(hfq_close, 1)), 20)) * (ts_rank(safe_div(abs(delta(hfq_close, 20)), rolling_sum(abs(delta(hfq_close, 1)), 20)), 20) - 0.5))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 40 / 联合 40 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.40% |
| `bt.beta` | 0.95810 |
| `bt.excess_0x` | -3.57% |
| `bt.excess_1x` | -8.82% |
| `bt.excess_2x` | -13.78% |
| `bt.ir` | -1.24880 |
| `bt.sharpe` | -0.01860 |
| `bt.turnover` | 21.61120 |
| `challenge.causal_high_vol_ic` | -0.01762 |
| `challenge.causal_low_vol_ic` | -0.00137 |
| `challenge.corr_log_float_mv` | -0.00290 |
| `challenge.corr_low_turn60` | 0.01840 |
| `challenge.corr_mom_230_20` | 0.00590 |
| `challenge.corr_ret5` | 0.01000 |
| `challenge.corr_rolling_beta60` | -0.02000 |
| `challenge.corr_vol10` | -0.05220 |
| `challenge.coverage` | 0.99790 |
| `challenge.daily_rank_autocorr` | 0.72920 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 26.79000 |
| `challenge.mean_ic` | -0.00538 |
| `challenge.nw_t10` | -0.73950 |
| `main.causal_high_vol_ic` | -0.03243 |
| `main.causal_low_vol_ic` | 0.00189 |
| `main.corr_log_float_mv` | 0.09240 |
| `main.corr_low_turn60` | -0.00530 |
| `main.corr_mom_230_20` | 0.00040 |
| `main.corr_ret5` | 0.23350 |
| `main.corr_rolling_beta60` | -0.00300 |
| `main.corr_vol10` | 0.12620 |
| `main.coverage` | 0.99790 |
| `main.daily_rank_autocorr` | 0.72560 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.44400 |
| `main.full_ic` | 0.00210 |
| `main.implied_turnover` | 22.02000 |
| `main.mean_ic` | -0.00658 |
| `main.nw_t10` | -0.76930 |
| `main.partial_ic` | -0.00296 |
| `main.partial_t` | -0.51800 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，Kaufman 多日路径效率的方向分离（上涨效率减下跌效率）刻画趋势流畅度而非单纯涨跌幅：流畅单边上涨后未来5日延续、流畅单边下跌后继续走弱，剧烈拉锯（低效率）倾向均值回复；效率的时序改善（当前效率高于自身过去20日）比绝对水平更具预测力，且需成交量放大确认；该信号在控制短期反转与动量后仍有增量信息。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，5日预测窗口，2023-01-09至2025-12-23密封留出期 · 边界限制：该假设在本次检验中未获支持：主项与残差IC均未达正向显著，需在更宽股票池或不同效率窗口下重新检验。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且不显著（NW t(10) 为负），分期（2023-2024 与 2025）方向一致为负；在控制短期反转与动量后，部分控制残差 IC 为负、完整控制残差 IC 虽转正但 t 值远低于 2，均不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号全样本与分期检验 · 边界限制：主项 IC 符号与假设预期相反，且所有显著性门槛均未通过，无法支持方向分离效率的增量预测价值。
- **[c3]**（置信度：`high`）回测层面，主项在 0x、1x、2x 交易成本下的超额收益均为负，年化收益为负、IR 与 Sharpe 为负，且换手率与隐含换手均处于较高水平，换手负担明显。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：2023-01-16至2025-12-22执行窗口，76次再平衡 · 边界限制：费后收益为负且换手高，说明即使存在微弱信号也被交易成本与换手侵蚀。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证实验（方向性对照，预期符号为正）观测到的平均秩相关为负且不显著，语义裁决为 unknown；结合主项与短期反转的相关性较高、与低换手相关性接近零，主项表现更可能被短期反转暴露与高换手噪声主导，而非独立的路径流畅度效应。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_vol10` · 适用范围：反证语义与因子相关性诊断 · 边界限制：反证语义裁决为 unknown，不能据此断言方向性机制被证伪，仅提示竞争解释更受数据支持。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为 rejects，历史七项门槛均未通过；主项与反证项在 2025 分期 IC 均为负且绝对值大于 2023-2024 分期，样本期后段表现更弱，结论外推需谨慎。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.days`、`challenge.days` · 适用范围：全样本与分期稳健性 · 边界限制：单一股票池与单一持有期（5日）设定，未检验其他效率窗口或持有期。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在更宽股票池、不同效率回看窗口与持有期下，分别检验上涨效率与下跌效率的独立方向效应，并加入成交量确认与效率时序改善项，同时以短期反转、动量与波动率作为完整控制变量做残差检验。
  - 依据：`main.corr_mom_230_20`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：未来研究设计 · 边界限制：当前数据仅支持中证500动态成分股与5日窗口，扩展检验需重新评估数据可得性与成本假设。
