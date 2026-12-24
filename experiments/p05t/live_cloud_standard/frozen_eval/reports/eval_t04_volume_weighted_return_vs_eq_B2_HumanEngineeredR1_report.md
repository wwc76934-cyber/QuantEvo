# 成交金额加权收益率与等权收益率差值的增量反证（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期内以成交金额加权的平均日收盘收益率减去同期等权平均日收盘收益率（衡量资金集中成交日是否集中在上涨日或下跌日），是否相对单纯等权累计收益率具有可检验的增量预测价值？请以等权收益率为反证并评估成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-rolling_mean(safe_div(amount, rolling_sum(amount, 20)) * ret(hfq_close, 1) - rolling_mean(ret(hfq_close, 1), 20), 20))`
- **反证表达式**：`rank(rolling_sum(ret(hfq_close, 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 21 / 联合 40 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.09% |
| `bt.beta` | 1.06100 |
| `bt.excess_0x` | -1.49% |
| `bt.excess_1x` | -4.71% |
| `bt.excess_2x` | -7.81% |
| `bt.ir` | -0.29850 |
| `bt.sharpe` | 0.15770 |
| `bt.turnover` | 12.75570 |
| `challenge.causal_high_vol_ic` | -0.07689 |
| `challenge.causal_low_vol_ic` | -0.01327 |
| `challenge.corr_log_float_mv` | 0.16430 |
| `challenge.corr_low_turn60` | -0.02070 |
| `challenge.corr_mom_230_20` | 0.00930 |
| `challenge.corr_ret5` | 0.42820 |
| `challenge.corr_rolling_beta60` | 0.00100 |
| `challenge.corr_vol10` | 0.21140 |
| `challenge.coverage` | 0.99590 |
| `challenge.daily_rank_autocorr` | 0.93150 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 14.03000 |
| `challenge.mean_ic` | -0.02898 |
| `challenge.nw_t10` | -2.14470 |
| `main.causal_high_vol_ic` | -0.04992 |
| `main.causal_low_vol_ic` | -0.00869 |
| `main.corr_log_float_mv` | 0.19540 |
| `main.corr_low_turn60` | -0.03730 |
| `main.corr_mom_230_20` | 0.17570 |
| `main.corr_ret5` | 0.00690 |
| `main.corr_rolling_beta60` | -0.02430 |
| `main.corr_vol10` | 0.14800 |
| `main.coverage` | 0.99590 |
| `main.daily_rank_autocorr` | 0.99340 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.03200 |
| `main.full_ic` | -0.00026 |
| `main.implied_turnover` | 9.00000 |
| `main.mean_ic` | -0.01887 |
| `main.nw_t10` | -1.35140 |
| `main.partial_ic` | -0.00429 |
| `main.partial_t` | -0.52900 |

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

- **[c1]**（置信度：`low`）成交金额加权平均日收益与等权平均日收益之差（取负后）在中期对动态中证500成分股未来5日收益具有正向预测力，且该增量在控制等权累计收益后仍应存留。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，样本外评估窗口，5日预测期 · 边界限制：该假设在本次程序化裁决中未获支持，主项与反证项方向均与预期相反。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且未达到显著性门槛，分期方向亦未呈现一致为正；程序化裁决为 rejects。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号全样本外评估窗口 · 边界限制：仅反映该评估窗口与当前公式设定下的统计表现。
- **[c3]**（置信度：`high`）在控制等权累计收益后，主项的部分控制残差与完整控制残差均未呈现正向显著增量，完整控制残差接近零且 t 值不显著。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号相对等权累计收益的增量检验 · 边界限制：残差检验依赖控制变量集合与线性秩相关框架。
- **[c4]**（置信度：`high`）回测在零成本、1x 与 2x 交易成本下的超额收益均为负，且换手水平较高，成本拖累随成本倍数上升而扩大。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项信号回测区间 · 边界限制：回测结果受再平衡频率与成本假设影响。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（等权累计收益）的语义裁决为 opposed：其观测方向与预期正向相反且显著，说明单纯等权累计收益本身在该窗口呈现反向关系，不能作为支持主项增量的证据，反而构成对主项方向假设的反证。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5` · 适用范围：反证项方向语义检验 · 边界限制：反证语义裁决与历史七门禁参考严格分离，不替代主项增量结论。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与反证项均存在与波动率、市值等风格因子的相关性，且高波动子样本 IC 更负，信号表现可能受风格暴露与样本区间结构影响，无法排除风格驱动的替代解释。
  - 依据：`main.corr_vol10`、`main.corr_log_float_mv`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：主项信号风格暴露与条件子样本 · 边界限制：相关性为秩相关，未做完整因子中性化分解。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更严格的因子中性化与更长样本窗口下，检验符号翻转与平滑参数对换手和残差增量的稳健性，并评估不同成本假设下的净超额。
  - 依据：`main.implied_turnover`、`main.daily_rank_autocorr`、`bt.turnover` · 适用范围：后续研究设计 · 边界限制：属于建议性检验方向，非本次已验证结论。
