# 中期上涨日成交金额占总成交金额之比（主动资金流入代理）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内收盘上涨日的成交金额总和占全部交易日成交金额总和之比（区分资金净流入累积与资金净流出派发），在剥离短期反转、换手率与市值暴露后，是否具有可交易的五日预测价值？请设计下跌日成交额占比或纯成交额增长作为反证并评估真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_sum(where(delta(hfq_close, 1) > 0, amount, 0), 20), rolling_sum(amount, 20)) - spearman_corr(safe_div(rolling_sum(where(delta(hfq_close, 1) > 0, amount, 0), 20), rolling_sum(amount, 20)), ret(hfq_close, 5), 20) * ts_rank(ret(hfq_close, 5), 20))`
- **反证表达式**：`neutral(safe_div(rolling_sum(amount, 20), rolling_sum(amount, 60)) - 1 - spearman_corr(safe_div(rolling_sum(amount, 20), rolling_sum(amount, 60)) - 1, ret(hfq_close, 5), 20) * ts_rank(ret(hfq_close, 5), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 79 / 联合 79 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.25% |
| `bt.beta` | 0.94920 |
| `bt.excess_0x` | -3.57% |
| `bt.excess_1x` | -8.68% |
| `bt.excess_2x` | -13.51% |
| `bt.ir` | -1.48820 |
| `bt.sharpe` | -0.01180 |
| `bt.turnover` | 20.90720 |
| `challenge.causal_high_vol_ic` | 0.00193 |
| `challenge.causal_low_vol_ic` | -0.00442 |
| `challenge.corr_log_float_mv` | 0.02550 |
| `challenge.corr_low_turn60` | -0.01130 |
| `challenge.corr_mom_230_20` | 0.00960 |
| `challenge.corr_ret5` | -0.00030 |
| `challenge.corr_rolling_beta60` | -0.00260 |
| `challenge.corr_vol10` | 0.03570 |
| `challenge.coverage` | 0.99160 |
| `challenge.daily_rank_autocorr` | 0.90460 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 22.09000 |
| `challenge.mean_ic` | -0.00286 |
| `challenge.nw_t10` | -0.62220 |
| `main.causal_high_vol_ic` | -0.00012 |
| `main.causal_low_vol_ic` | -0.00036 |
| `main.corr_log_float_mv` | 0.03820 |
| `main.corr_low_turn60` | -0.03650 |
| `main.corr_mom_230_20` | 0.02160 |
| `main.corr_ret5` | -0.13520 |
| `main.corr_rolling_beta60` | -0.00410 |
| `main.corr_vol10` | 0.00220 |
| `main.coverage` | 0.99160 |
| `main.daily_rank_autocorr` | 0.87550 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.23400 |
| `main.full_ic` | -0.00091 |
| `main.implied_turnover` | 21.00000 |
| `main.mean_ic` | -0.00030 |
| `main.nw_t10` | -0.06970 |
| `main.partial_ic` | 0.00129 |
| `main.partial_t` | 0.35100 |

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

- **[c1]**（置信度：`medium`）上涨日成交额占比在剥离短期反转（corr_ret5）后仍保留资金净流入累积的增量信息：若该占比在剔除 5 日反转暴露后横截面排名仍显著为正，则说明资金流入累积并非反转的代理；反之若残差 IC 归零，则原信号仅为短期反转的镜像。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic`、`main.corr_ret5` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，日频横截面 · 边界限制：该假设以残差 IC 显著为正为判据，但本样本中主项与残差 IC 均未达到显著为正，故假设未被支持；结论受样本期与成分股动态调整影响。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关（main.mean_ic）为负且绝对值很小，Newey-West t 统计量（main.nw_t10）接近零，未达到正向显著；分期看 2023-2024 为正、2025 为负，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项信号全样本与分期 · 边界限制：仅反映秩相关统计，不构成因果推断；分期样本长度不对称。
- **[c3]**（置信度：`high`）部分控制残差 IC（main.partial_ic）为正但 t 值（main.partial_t）远低于常规阈值；完整控制残差 IC（main.full_ic）为负且 t 值（main.full_ctrl_t10）为负，均未通过显著性门槛。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：剥离短期反转、换手率与市值暴露后的残差检验 · 边界限制：残差 IC 符号在部分控制与完整控制之间翻转，提示控制变量集合对结论敏感。
- **[c4]**（置信度：`high`）回测超额收益在零成本、1x 与 2x 交易成本下均为负（bt.excess_0x、bt.excess_1x、bt.excess_2x），年化收益与信息比率亦为负；换手率（bt.turnover）与隐含换手（main.implied_turnover）处于高位，交易成本负担显著。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.turnover`、`main.implied_turnover` · 适用范围：2023-01-16至2025-12-22执行窗口，76次调仓 · 边界限制：成本假设为线性比例模型，未刻画冲击成本与容量约束；换手口径为组合层面估算。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（下跌日成交额占比/纯成交额增长构造）的平均秩相关为负且 t 值不显著，反证语义判定为 unknown，未能提供增量信息的正向佐证；同时主项与 5 日反转的相关性（main.corr_ret5）为负，与低换手相关性（main.corr_low_turn60）为负，提示原信号可能更多承载反转与高换手暴露而非独立资金流信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：反证构造与暴露相关性诊断 · 边界限制：反证语义为 unknown，不能据此断言原信号完全等价于反转镜像；相关性为线性/秩相关，未排除非线性关系。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为 rejects，历史七项门禁均未通过；主项与反证项的日度排名自相关（main.daily_rank_autocorr、challenge.daily_rank_autocorr）较高，隐含换手偏高，且样本仅覆盖单一指数成分与有限年份，结论外推需谨慎。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.implied_turnover`、`challenge.implied_turnover`、`main.days`、`challenge.days` · 适用范围：门禁裁决与样本覆盖范围 · 边界限制：未覆盖其他指数、其他市场状态与更长历史；未做容量与冲击成本压力测试。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同指数域上，以行业中性化后的残差 IC 与分层组合检验，并引入非线性反转控制与冲击成本模型，复核上涨日成交额占比是否在特定波动或流动性状态下存在条件性增量信息。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.corr_vol10`、`challenge.corr_vol10` · 适用范围：条件性增量信息的后续验证设计 · 边界限制：当前高/低波动分组 IC 均接近零且符号不一致，条件性假设缺乏先验支持。
