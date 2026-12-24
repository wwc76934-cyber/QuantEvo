# 下跌日负收益振幅占总收益波动之比（下行风险份额）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内下跌日负收益率绝对值累计（或下行半波动）占全部交易日绝对收益率累计之比，是否比无方向总波动率更能捕捉恐慌抛压与下行风险补偿？请明确控制传统 10 日波动率与短期反转，设计反证并评估费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_sum(negative(ret(hfq_close, 1)), 20), rolling_sum(abs(ret(hfq_close, 1)), 20)))`
- **反证表达式**：`rank(safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20), rolling_sum(abs(ret(hfq_close, 1)), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.96% |
| `bt.beta` | 0.93800 |
| `bt.excess_0x` | -1.25% |
| `bt.excess_1x` | -5.74% |
| `bt.excess_2x` | -10.02% |
| `bt.ir` | -0.52780 |
| `bt.sharpe` | 0.13050 |
| `bt.turnover` | 17.86670 |
| `challenge.causal_high_vol_ic` | -0.07965 |
| `challenge.causal_low_vol_ic` | -0.00511 |
| `challenge.corr_log_float_mv` | 0.16120 |
| `challenge.corr_low_turn60` | -0.02040 |
| `challenge.corr_mom_230_20` | 0.01310 |
| `challenge.corr_ret5` | 0.42750 |
| `challenge.corr_rolling_beta60` | -0.00240 |
| `challenge.corr_vol10` | 0.21240 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.93160 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 14.04000 |
| `challenge.mean_ic` | -0.02351 |
| `challenge.nw_t10` | -1.93110 |
| `main.causal_high_vol_ic` | 0.07965 |
| `main.causal_low_vol_ic` | 0.00511 |
| `main.corr_log_float_mv` | -0.16120 |
| `main.corr_low_turn60` | 0.02040 |
| `main.corr_mom_230_20` | -0.01310 |
| `main.corr_ret5` | -0.42750 |
| `main.corr_rolling_beta60` | 0.00240 |
| `main.corr_vol10` | -0.21240 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93160 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.23400 |
| `main.full_ic` | 0.00163 |
| `main.implied_turnover` | 14.04000 |
| `main.mean_ic` | 0.02351 |
| `main.nw_t10` | 1.93110 |
| `main.partial_ic` | 0.01345 |
| `main.partial_t` | 1.64100 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）下行风险占比（20日下跌日负收益绝对值累计占全部绝对收益累计之比）刻画恐慌抛压集中度与下行风险补偿需求；占比越高，未来5日预期收益越高，且在控制10日总波动率与5日短期反转后仍具增量信息。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，20日回看/5日前瞻 · 边界限制：该假设的增量性依赖控制变量设定；当前证据显示控制后残差IC接近零且不显著，假设未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正但未达到常规显著性门槛，NW t(10)低于2；分期方向一致为正，2025年子期显著性强于2023-2024年。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：全样本主项IC与分期稳定性 · 边界限制：主项显著性不足，不能据此断言因子有效；分期样本量不均衡。
- **[c3]**（置信度：`high`）在部分控制与完整控制（含10日波动率与5日反转）后，残差IC大幅衰减：部分控制残差IC为正但t值不足2，完整控制残差IC接近零且t值远低于2，增量信息未通过门禁。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：控制传统波动率与短期反转后的增量检验 · 边界限制：残差IC接近零说明主项信息可能已被控制变量吸收，但不排除其他控制设定下存在弱增量。
- **[c4]**（置信度：`high`）费后表现不佳：0x、1x、2x成本下超额均为负，且随成本上升恶化；组合换手负担高，隐含换手与实现换手均处于较高水平，IR为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir` · 适用范围：多头组合费后超额与换手评估 · 边界限制：换手高企使成本敏感性放大；未考虑其他执行优化或持有期调整。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（上涨日正收益占比）与主项呈镜像关系，其平均IC为负且方向与预期一致但语义裁决为unknown；主项与5日反转、10日波动率存在明显相关性，提示主项信号可能主要反映短期反转与波动率暴露而非独立的下行风险补偿。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_low_turn60` · 适用范围：反证方向性与竞争性解释 · 边界限制：反证语义裁决为unknown，不能据此确认方向性；相关性为横截面秩相关，不能直接等同于因果吸收。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t值、部分与完整控制残差显著性、1x/2x成本超额及历史第7项对照均未通过；因此不能声称因子整体通过检验，结论仅适用于当前样本与设定。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：门禁裁决与结论边界 · 边界限制：门禁为多条件联合判定，单项接近门槛不改变整体拒绝结论；样本外与不同市场状态下的表现未验证。
