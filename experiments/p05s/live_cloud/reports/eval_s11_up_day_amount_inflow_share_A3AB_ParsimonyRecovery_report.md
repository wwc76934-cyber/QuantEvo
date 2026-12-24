# 中期上涨日成交金额占总成交金额之比（主动资金流入代理）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内收盘上涨日的成交金额总和占全部交易日成交金额总和之比（区分资金净流入累积与资金净流出派发），在剥离短期反转、换手率与市值暴露后，是否具有可交易的五日预测价值？请设计下跌日成交额占比或纯成交额增长作为反证并评估真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(rolling_sum(where(sign(delta(hfq_close, 1)) < 0, amount, 0), 60), rolling_sum(amount, 60)), 20))`
- **反证表达式**：`neutral(rolling_mean(safe_div(rolling_sum(where(sign(delta(hfq_close, 1)) > 0, amount, 0), 60), rolling_sum(amount, 60)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 80 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -1.36% |
| `bt.beta` | 0.97600 |
| `bt.excess_0x` | -7.93% |
| `bt.excess_1x` | -9.69% |
| `bt.excess_2x` | -11.42% |
| `bt.ir` | -1.28060 |
| `bt.sharpe` | -0.06100 |
| `bt.turnover` | 7.44250 |
| `challenge.causal_high_vol_ic` | -0.00154 |
| `challenge.causal_low_vol_ic` | -0.00534 |
| `challenge.corr_log_float_mv` | 0.15220 |
| `challenge.corr_low_turn60` | -0.15830 |
| `challenge.corr_mom_230_20` | 0.19470 |
| `challenge.corr_ret5` | 0.02070 |
| `challenge.corr_rolling_beta60` | 0.01370 |
| `challenge.corr_vol10` | 0.13090 |
| `challenge.coverage` | 0.99150 |
| `challenge.daily_rank_autocorr` | 0.99860 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.32000 |
| `challenge.mean_ic` | -0.00440 |
| `challenge.nw_t10` | -0.58390 |
| `main.causal_high_vol_ic` | -0.00047 |
| `main.causal_low_vol_ic` | -0.00560 |
| `main.corr_log_float_mv` | -0.11830 |
| `main.corr_low_turn60` | 0.06510 |
| `main.corr_mom_230_20` | -0.17140 |
| `main.corr_ret5` | -0.03000 |
| `main.corr_rolling_beta60` | 0.05170 |
| `main.corr_vol10` | -0.01960 |
| `main.coverage` | 0.99150 |
| `main.daily_rank_autocorr` | 0.99860 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.76600 |
| `main.full_ic` | -0.00445 |
| `main.implied_turnover` | 2.31000 |
| `main.mean_ic` | -0.00433 |
| `main.nw_t10` | -0.59130 |
| `main.partial_ic` | -0.00134 |
| `main.partial_t` | -0.23300 |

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

- **[c1]**（置信度：`high`）若上涨日成交额占比的负 IC 反映真实的资金派发/反转效应而非噪声，则方向反转后的下跌日成交额占比应呈现显著正 IC 与正毛超额；若反转后 IC 仍不显著或仍为负，则该成交额占比结构在剥离短期反转、换手与市值后无方向性可交易信息，应判定证伪。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23 sealed_holdout，5日预测窗口，行业中性化后 · 边界限制：该假设以方向反转作为可交易性判据，未覆盖非线性或条件依赖的预测结构。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项上涨日成交额占比的平均秩相关为负且数值很小，Newey-West t 统计量绝对值远低于常规显著性门槛，未达到主项 IC 与显著性门禁；分期看方向不一致，2023-2024 为负、2025 转为正，均不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项全样本与分期（2023-2024、2025） · 边界限制：分期样本长度不等，2025 期天数较少，分期方向翻转可能受样本波动影响。
- **[c3]**（置信度：`high`）在剥离短期反转、换手率与市值暴露后，主项部分控制残差 IC 与完整控制残差 IC 均为负且 t 统计量不显著，说明控制暴露后不存在正向可交易残差信息；同时主项与低换手代理的相关为正，指向其暴露于更低原始换手，与市值相关为负。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_low_turn60`、`main.corr_log_float_mv`、`main.corr_ret5` · 适用范围：主项全样本控制回归残差与暴露相关性 · 边界限制：控制变量集限于短期反转、换手与市值等给定暴露，未穷尽所有风格因子。
- **[c4]**（置信度：`high`）主项组合在零成本、1x 与 2x 交易成本下的超额收益均为负，且随成本上升进一步恶化；组合换手率处于较高水平，隐含换手同样偏高，成本负担显著。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项多空组合回测，76 次再平衡，2023-01-16 至 2025-12-22 执行 · 边界限制：回测未计入冲击成本的日内非线性与容量约束，实际成本可能更高。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义要求方向反转后 IC 显著为正，但实际观测到的反证平均 IC 为负且 t 统计量不显著，语义裁决为 unknown；因此方向反转并未提供支持性证据，主项负 IC 更可能源于噪声或与换手/市值等暴露的共线，而非可被反向利用的派发效应。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`challenge.corr_log_float_mv`、`challenge.corr_ret5` · 适用范围：反证（下跌日成交额占比）全样本与暴露相关性 · 边界限制：反证与主项高度镜像，二者相关性结构相近，难以完全区分方向性信息与共同暴露。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为 rejects，历史七项门禁均未通过，因此不能声称该因子通过任何正向检验；主项与反证在分期上方向均不稳定，且日度秩自相关极高，提示信号变化缓慢、有效独立信息有限。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.days`、`challenge.days` · 适用范围：全样本门禁与信号持续性诊断 · 边界限制：高秩自相关会压低有效样本量，使 t 统计量的解释需谨慎。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更细的行业中性化与流动性分层下检验该占比结构是否存在条件性预测力，并引入纯成交额增长作为独立对照，同时用更严格的成本模型与容量约束复核其可交易性。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.corr_vol10` · 适用范围：后续研究设计建议 · 边界限制：当前证据不足以支持该结构在任一条件下具备稳定可交易性。
