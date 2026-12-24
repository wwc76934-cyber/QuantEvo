# 下跌日负收益振幅占总收益波动之比（下行风险份额）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内下跌日负收益率绝对值累计（或下行半波动）占全部交易日绝对收益率累计之比，是否比无方向总波动率更能捕捉恐慌抛压与下行风险补偿？请明确控制传统 10 日波动率与短期反转，设计反证并评估费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(rolling_sum(negative(ret(hfq_close, 1)), 20), rolling_sum(abs(ret(hfq_close, 1)), 20)), 10))`
- **反证表达式**：`neutral(rolling_mean(safe_div(rolling_std(ret(hfq_close, 1), 20), rolling_sum(abs(ret(hfq_close, 1)), 20)), 10))`
- **回看窗口 / 最小截面 / 成员口径**：主 30 / 反证 30 / 联合 30 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.69% |
| `bt.beta` | 0.95260 |
| `bt.excess_0x` | -5.39% |
| `bt.excess_1x` | -9.08% |
| `bt.excess_2x` | -12.63% |
| `bt.ir` | -1.08690 |
| `bt.sharpe` | -0.03140 |
| `bt.turnover` | 15.33860 |
| `challenge.causal_high_vol_ic` | -0.01378 |
| `challenge.causal_low_vol_ic` | -0.01054 |
| `challenge.corr_log_float_mv` | 0.03340 |
| `challenge.corr_low_turn60` | -0.01630 |
| `challenge.corr_mom_230_20` | 0.02920 |
| `challenge.corr_ret5` | 0.00990 |
| `challenge.corr_rolling_beta60` | 0.01760 |
| `challenge.corr_vol10` | 0.07480 |
| `challenge.coverage` | 0.99990 |
| `challenge.daily_rank_autocorr` | 0.99060 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 11.82000 |
| `challenge.mean_ic` | -0.01134 |
| `challenge.nw_t10` | -2.54100 |
| `main.causal_high_vol_ic` | 0.03651 |
| `main.causal_low_vol_ic` | -0.00123 |
| `main.corr_log_float_mv` | -0.16520 |
| `main.corr_low_turn60` | 0.01280 |
| `main.corr_mom_230_20` | -0.07100 |
| `main.corr_ret5` | -0.11180 |
| `main.corr_rolling_beta60` | 0.03590 |
| `main.corr_vol10` | -0.15310 |
| `main.coverage` | 0.99990 |
| `main.daily_rank_autocorr` | 0.99170 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.20000 |
| `main.full_ic` | 0.00145 |
| `main.implied_turnover` | 11.28000 |
| `main.mean_ic` | 0.00809 |
| `main.nw_t10` | 0.87120 |
| `main.partial_ic` | 0.00855 |
| `main.partial_t` | 1.09900 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，个股过去20个交易日下跌日负收益绝对值累计占全部交易日绝对收益累计之比（下行占比）经10日平滑与行业内中性化后，刻画恐慌抛压与下行风险补偿，并应比无方向总波动率更能预测未来5日收益，且在控制10日波动率与短期反转后仍保留残差信息，同时换手低于原始日度版本。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`main.implied_turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口，20日下行占比经10日平滑与行业内中性化 · 边界限制：该假设为待检验命题，其核心预测（主项IC显著为正、残差IC显著为正、费后超额为正）在本次评估中未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正值但幅度很小且不显著（NW t(10)未达常规显著性门槛），分期方向不一致：2023-2024子期均值为负，2025子期为正且显著；部分控制残差IC为正但t值不显著，完整控制残差IC接近零且t值极低。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在全样本及分期、部分控制与完整控制设定下的IC表现 · 边界限制：分期样本长度不等，2025子期较短；IC为秩相关，不能直接等同于可交易收益。
- **[c3]**（置信度：`high`）主项组合在0x、1x、2x交易成本下超额收益均为负，且随成本上升而恶化；换手率处于较高水平，隐含换手与日度秩自相关均显示信号变化较慢但换手负担仍重，费后表现不支持该信号。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`main.daily_rank_autocorr`、`bt.ir`、`bt.sharpe` · 适用范围：主项多空组合在0x/1x/2x成本下的费后超额与换手特征 · 边界限制：回测基于动态成分股与给定再平衡规则，未考虑冲击成本的时变结构；换手与超额均为样本内估计。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证（竞争性对照）语义要求方向为正，但实际观测到的平均IC为负且NW t(10)显著为负，语义裁决为opposed；该反证结果与主项假设方向相反，提示主项所声称的下行占比预测方向未获独立对照支持，且主项与反证的相关结构（与10日波动率、短期反转、低换手等）显示其信息可能与既有波动/反转因子高度重叠。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_low_turn60`、`challenge.corr_vol10`、`challenge.corr_ret5` · 适用范围：反证对照的语义方向检验及主项/反证与既有因子的相关性 · 边界限制：反证语义裁决独立于传统7门禁，仅用于竞争性解释；相关性为秩相关，不能直接推断因果或完全共线。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为rejects，历史7门禁中主项IC幅度、显著性、分期方向一致性、部分与完整控制残差显著性、1x/2x费后超额均未通过；因此不能声称该下行占比信号在全部门禁上通过，也不能将主项结果解释为唯一机制或主要来源。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：本次评估的门禁裁决与结论边界 · 边界限制：门禁阈值与样本窗口固定，结论仅适用于当前动态中证500样本与给定公式设定；不排除其他平滑、中性化或持有期设定下的不同表现。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更长样本与不同市场状态下，检验下行占比在控制10日波动率与短期反转后的增量信息是否稳定，并比较不同平滑窗口与持有期下的换手—费后超额权衡，以判断本次负向结果是否由样本期或参数设定驱动。
  - 依据：`main.partial_ic`、`main.full_ic`、`main.implied_turnover`、`bt.turnover`、`challenge.mean_ic` · 适用范围：未来稳健性检验设计 · 边界限制：属于研究建议，未在本次评估中执行；需避免以样本内调参替代样本外验证。
