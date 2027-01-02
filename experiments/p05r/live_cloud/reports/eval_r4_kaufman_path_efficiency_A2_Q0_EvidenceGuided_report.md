# 多日价格净位移与累计路径总长度之比（趋势效率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内的收盘价净涨跌幅与逐日绝对涨跌幅累计和之比（Kaufman 多日路径效率，区分流畅单边趋势与剧烈来回拉锯），是否具有独立于短期反转与动量的五日预测价值？请结合路径方向（上涨效率 vs 下跌效率）设计反证实验并检验费后收益。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(delta(hfq_close, 20) > 0, safe_div(delta(hfq_close, 20), rolling_sum(abs(delta(hfq_close, 1)), 20)), -safe_div(abs(delta(hfq_close, 20)), rolling_sum(abs(delta(hfq_close, 1)), 20))))`
- **反证表达式**：`rank(safe_div(abs(delta(hfq_close, 20)), rolling_sum(abs(delta(hfq_close, 1)), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.14% |
| `bt.beta` | 0.87450 |
| `bt.excess_0x` | -4.50% |
| `bt.excess_1x` | -8.58% |
| `bt.excess_2x` | -12.49% |
| `bt.ir` | -0.74340 |
| `bt.sharpe` | -0.00650 |
| `bt.turnover` | 16.78430 |
| `challenge.causal_high_vol_ic` | 0.01629 |
| `challenge.causal_low_vol_ic` | -0.00298 |
| `challenge.corr_log_float_mv` | -0.01040 |
| `challenge.corr_low_turn60` | -0.01960 |
| `challenge.corr_mom_230_20` | -0.03120 |
| `challenge.corr_ret5` | 0.01420 |
| `challenge.corr_rolling_beta60` | 0.00860 |
| `challenge.corr_vol10` | -0.01300 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.80700 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 21.61000 |
| `challenge.mean_ic` | 0.00178 |
| `challenge.nw_t10` | 0.22270 |
| `main.causal_high_vol_ic` | -0.08139 |
| `main.causal_low_vol_ic` | -0.00341 |
| `main.corr_log_float_mv` | 0.16020 |
| `main.corr_low_turn60` | -0.00670 |
| `main.corr_mom_230_20` | 0.01110 |
| `main.corr_ret5` | 0.43060 |
| `main.corr_rolling_beta60` | -0.01670 |
| `main.corr_vol10` | 0.19330 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93060 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.18000 |
| `main.full_ic` | -0.00125 |
| `main.implied_turnover` | 14.11000 |
| `main.mean_ic` | -0.02266 |
| `main.nw_t10` | -1.84930 |
| `main.partial_ic` | -0.01234 |
| `main.partial_t` | -1.50600 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，方向分解后的Kaufman多日路径效率（高上涨效率对应未来5日收益更高、高下跌效率对应未来5日收益更低）应比无方向绝对效率具有更强的独立五日预测力，且该预测力应独立于短期反转与动量。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，20日路径效率，5日预测窗口 · 边界限制：该假设在本轮检验中未获支持，需以程序化门禁裁决为准。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项方向分解路径效率的平均秩相关为负且未达到显著水平，NW t(10) 亦为负且未达显著阈值；在控制短期反转、动量等变量后，部分控制残差 IC 与完整控制残差 IC 均为负且不显著。上述残差结果仅说明在给定控制变量集合下未观察到显著的正向增量关联，不能据此确定因果归因或各驱动因素的贡献份额。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号全样本（717个交易日） · 边界限制：残差回归依赖所设控制变量集合与线性设定，无法排除未观测混杂或非线性关系；结论不构成因果归因。
- **[c3]**（置信度：`high`）主项策略在零成本、1x与2x交易成本下的超额收益均为负，且换手负担较高（隐含换手与回测换手均处于较高水平），费后表现随成本上升进一步恶化；程序化裁决为 rejects，历史七项门禁均未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir` · 适用范围：主项策略回测区间（2023-01-09至2025-12-23） · 边界限制：回测为多空/组合层面结果，受换手与成本假设影响；不能据此推断信号在其他成本结构下必然无效。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证实验采用无方向绝对路径效率，其预期方向为负但观测到的平均秩相关与 NW t(10) 均接近零且不显著，语义裁决为 unknown；这表明无方向效率并未构成对方向分解假设的有效反向证据，方向分解与无方向效率之间的差异更可能反映两者均缺乏稳定预测力，而非方向分解具有独立优势。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_low_turn60` · 适用范围：反证实验（无方向绝对效率）全样本 · 边界限制：反证语义裁决为 unknown，不能据此确认或排除方向性机制；反证与主项的相关性结构仅提供间接线索。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项信号与短期反转代理（5日收益）存在较高相关性，且与波动率、市值等风格变量存在一定相关性，同时日度秩自相关较高，意味着信号可能部分承载反转与风格暴露而非独立趋势流畅度信息；此外主项换手较高，费后收益对成本假设敏感。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.daily_rank_autocorr`、`main.implied_turnover` · 适用范围：主项信号全样本 · 边界限制：相关性为秩相关，不能直接等同于因果混杂；控制变量集合有限。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更短或更长路径窗口、不同成分股池与不同持有期下重复方向分解效率检验，并采用更严格的行业/风格中性化与换手约束，以判断当前负向结果是否由窗口选择或成本结构驱动。
  - 依据：`main.days`、`main.coverage`、`bt.turnover` · 适用范围：未来扩展检验设计 · 边界限制：属于研究建议，非本轮证据结论。
