# 收盘收益率波动率期限斜率与聚集持续性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股短期收盘收益率波动率与中长期波动率之比所刻画的波动聚集/风险状态斜率，是否比静态波动水平更能稳健预测未来五日收益？请重点检验其相对传统 10 日波动率与换手的增量残差，并在控制双周换手成本的前提下分析不同市场波动环境下的表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`FORMULA_MISMATCH` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(log(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 20))), 5))`
- **反证表达式**：`neutral(rolling_mean(log(safe_div(rolling_std(ret(hfq_close, 1), 10), rolling_std(ret(hfq_close, 1), 20))), 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 25 / 反证 25 / 联合 25 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.21% |
| `bt.beta` | 0.98130 |
| `bt.excess_0x` | -2.86% |
| `bt.excess_1x` | -8.64% |
| `bt.excess_2x` | -14.07% |
| `bt.ir` | -1.38780 |
| `bt.sharpe` | -0.00970 |
| `bt.turnover` | 23.53250 |
| `challenge.causal_high_vol_ic` | -0.03079 |
| `challenge.causal_low_vol_ic` | -0.00094 |
| `challenge.corr_log_float_mv` | 0.00160 |
| `challenge.corr_low_turn60` | 0.02030 |
| `challenge.corr_mom_230_20` | -0.02560 |
| `challenge.corr_ret5` | 0.05210 |
| `challenge.corr_rolling_beta60` | -0.00760 |
| `challenge.corr_vol10` | 0.37090 |
| `challenge.coverage` | 0.99950 |
| `challenge.daily_rank_autocorr` | 0.95310 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 33.46000 |
| `challenge.mean_ic` | -0.00831 |
| `challenge.nw_t10` | -1.59930 |
| `main.causal_high_vol_ic` | -0.02977 |
| `main.causal_low_vol_ic` | -0.00018 |
| `main.corr_log_float_mv` | 0.00720 |
| `main.corr_low_turn60` | 0.02170 |
| `main.corr_mom_230_20` | -0.01760 |
| `main.corr_ret5` | 0.10820 |
| `main.corr_rolling_beta60` | -0.01330 |
| `main.corr_vol10` | 0.29650 |
| `main.coverage` | 0.99950 |
| `main.daily_rank_autocorr` | 0.92640 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.16200 |
| `main.full_ic` | 0.00922 |
| `main.implied_turnover` | 28.77000 |
| `main.mean_ic` | -0.00749 |
| `main.nw_t10` | -1.47560 |
| `main.partial_ic` | -0.00603 |
| `main.partial_t` | -1.43700 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）短期（5 日）与中期（20 日）已实现波动率之比经行业中性化与 5 日平滑后，其横截面差异可能提供超越传统 10 日波动率与换手的未来五日收益增量信息，且换手与成本拖累可控。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01 至 2025-12 的样本外评估窗口 · 边界限制：该假设在本次评估中未获得方向性支持：主项 IC 为负、成本后超额为负，且程序化裁决为 rejects；假设仅作为待检验命题保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且未达到显著性门槛，NW t(10) 亦为负且绝对值低于 2；分期看 2023–2024 与 2025 两个子区间方向均为负，未呈现方向一致为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项信号在 sealed_holdout 评估窗口的横截面秩相关统计 · 边界限制：统计表由程序自动生成；负向 IC 可能受 2025 年子区间拖累，样本期长度有限。
- **[c3]**（置信度：`high`）在部分控制残差下主项 IC 为负且 t 值未达显著门槛；在完整控制残差下 full_ic 为正且 full_ctrl_t10 超过 2，但该正向残差与主项原始负 IC 并存，不能据此声称整体通过。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：控制传统 10 日波动率与换手后的增量残差检验 · 边界限制：完整控制残差为正仅说明在特定控制集下残差方向，不能替代主项方向与成本后表现的联合门禁。
- **[c4]**（置信度：`high`）回测层面 0x、1x、2x 成本下的超额收益均为负，年化收益与信息比率亦为负，换手水平较高，成本后拖累随成本倍数上升而扩大。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.turnover`、`bt.beta`、`bt.sharpe` · 适用范围：主项信号在双周换手成本假设下的组合回测 · 边界限制：回测结果依赖换手与成本假设；beta 接近 1 表明组合与基准暴露相近，超额为负不能归因于市场方向。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义检验（incremental，期望方向为正）观测到的平均 IC 为负且 NW t(10) 为负、未达显著，语义裁决为 unknown；这提示主项相对挑战项的增量方向与预期相反，不能排除主项信号主要反映与波动水平相关的共同成分而非独立增量。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`challenge.corr_vol10`、`main.corr_ret5`、`challenge.corr_ret5` · 适用范围：主项与 10 日波动率挑战项的增量对照及横截面相关性 · 边界限制：反证语义裁决与历史七门禁参考严格分离；unknown 语义下不能断言增量机制成立或彻底否定。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与 10 日波动率存在较高横截面相关性，且与短期收益、换手等变量存在一定相关，信号可能部分被传统波动率与换手解释；此外 corr_low_turn60 为正指向更低原始换手，但隐含换手仍处于较高水平，成本敏感性构成实质约束。
  - 依据：`main.corr_vol10`、`challenge.corr_vol10`、`main.corr_ret5`、`main.corr_low_turn60`、`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr` · 适用范围：信号相关结构与换手特征诊断 · 边界限制：相关性为横截面统计，不能直接等同于因果解释；换手估计依赖隐含换手口径。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同市场波动环境下分层检验主项的条件表现，并采用更严格的增量回归与成本敏感性分析，以判断负向主项 IC 是否稳定以及完整控制残差正向是否可复现。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：高/低波动环境下的条件 IC 与增量稳健性 · 边界限制：当前高/低波动环境条件 IC 均为负，尚不足以支持条件性正向结论；需扩展样本与市场状态划分。
