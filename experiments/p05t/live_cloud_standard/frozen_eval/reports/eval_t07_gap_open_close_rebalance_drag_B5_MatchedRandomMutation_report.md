# 日内开收盘收益反转信号的衰减半衰期与换手成本平衡（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，日内收益率（close/open - 1）的短期滚动均值通常伴随极高换手率。请研究不同平滑周期下 0x→1x 交易成本拖累的变化规律，判断其毛超额是否足以覆盖双周调仓摩擦，若不能覆盖须如实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(hfq_close / hfq_open - 1, 20))`
- **反证表达式**：`rank(rolling_mean(hfq_close / hfq_open - 1, 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 5 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -6.23% |
| `bt.beta` | 1.06050 |
| `bt.excess_0x` | -10.82% |
| `bt.excess_1x` | -14.15% |
| `bt.excess_2x` | -17.36% |
| `bt.ir` | -1.04740 |
| `bt.sharpe` | -0.23650 |
| `bt.turnover` | 14.64100 |
| `challenge.causal_high_vol_ic` | -0.07203 |
| `challenge.causal_low_vol_ic` | -0.00101 |
| `challenge.corr_log_float_mv` | 0.09130 |
| `challenge.corr_low_turn60` | -0.02260 |
| `challenge.corr_mom_230_20` | 0.02230 |
| `challenge.corr_ret5` | 0.90080 |
| `challenge.corr_rolling_beta60` | 0.00270 |
| `challenge.corr_vol10` | 0.09740 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.76280 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.01000 |
| `challenge.mean_ic` | -0.01854 |
| `challenge.nw_t10` | -1.71520 |
| `main.causal_high_vol_ic` | -0.07551 |
| `main.causal_low_vol_ic` | -0.01649 |
| `main.corr_log_float_mv` | 0.17880 |
| `main.corr_low_turn60` | -0.09840 |
| `main.corr_mom_230_20` | 0.03740 |
| `main.corr_ret5` | 0.38030 |
| `main.corr_rolling_beta60` | 0.01740 |
| `main.corr_vol10` | 0.24170 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93650 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.47800 |
| `main.full_ic` | -0.00348 |
| `main.implied_turnover` | 13.17000 |
| `main.mean_ic` | -0.03106 |
| `main.nw_t10` | -2.43040 |
| `main.partial_ic` | -0.01841 |
| `main.partial_t` | -2.26900 |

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

- **[c1]**（置信度：`medium`）日内收益（close/open-1）的短期滚动均值可能反映日内买卖压力或流动性溢价，但该信号换手极高；拉长平滑窗口应提高信号自相关、降低换手，并使 1x 成本拖累递减；若双周调仓口径下 1x 净超额仍为负，则毛超额不足以覆盖摩擦，应证伪。
  - 依据：`main.mean_ic`、`main.implied_turnover`、`main.daily_rank_autocorr`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，主项20日与挑战项5日滚动均值，双周调仓，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设的机制部分（买卖压力/流动性溢价）未被直接识别；窗口平滑与换手的关系仅由主项与挑战项两个窗口的对比间接支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（20日滚动均值）平均秩相关为负且 NW t(10) 显著为负，覆盖率为满覆盖；分期看两个子区间平均秩相关均为负，2025年子区间负向更强。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.coverage`、`main.days` · 适用范围：主项20日窗口，全样本与2023-2024、2025两个子区间 · 边界限制：仅反映秩相关方向与显著性，不构成对收益来源的因果解释。
- **[c3]**（置信度：`high`）在完整控制变量下主项残差 IC 为负且 t 值不显著，部分控制残差 IC 为负且 t 值显著为负；主项与短周期收益、波动率、对数流通市值等控制变量存在一定相关性。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv` · 适用范围：主项20日窗口，完整控制与部分控制残差检验 · 边界限制：控制变量集合与残差构造方式由程序固定，残差 IC 为负仅说明在给定控制下无正向增量，不排除其他未纳入控制的因素。
- **[c4]**（置信度：`high`）回测口径下主项 0x、1x、2x 成本超额均为负，且随成本倍数上升而进一步恶化；年化收益、IR 与 Sharpe 均为负，换手率处于很高水平，隐含换手亦高。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：双周调仓回测，76次调仓，2023-01-16至2025-12-22执行区间 · 边界限制：0x 毛超额已为负，成本拖累的比较是在负基线之上进行，不能据此推断正毛超额下的成本弹性。
- **[c5]**（置信度：`high`）挑战项（5日滚动均值）平均秩相关为负但 NW t(10) 未达显著，日度秩自相关低于主项，隐含换手高于主项；其与短周期收益的相关性明显高于主项。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.daily_rank_autocorr`、`challenge.implied_turnover`、`challenge.corr_ret5` · 适用范围：挑战项5日窗口，全样本与子区间 · 边界限制：挑战项仅提供一个更短窗口，无法据此完整刻画换手随平滑周期的单调变化曲线。

### 竞争解释与反证分析

- **[c6]**（置信度：`medium`）反证语义下挑战项平均秩相关为负、NW t(10) 为负且语义裁决为 unknown，与“信号方向为正”的竞争性预期不一致；同时主项与短周期收益高度相关，提示观测到的负向关系可能部分由短周期反转或高波动暴露驱动，而非独立的日内买卖压力溢价。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：反证对照与因果分层 IC 检验 · 边界限制：反证语义裁决为 unknown，不能据此断言存在确定的反向机制；因果分层 IC 为负仅提示高/低波动分组下方向一致为负。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）程序化门禁裁决为 rejects，历史七项门禁均未通过；因此不能声称信号通过任何正向检验，也不能声称毛超额足以覆盖双周调仓摩擦。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0 程序化裁决与历史门禁 · 边界限制：门禁未通过是对当前设定（20日/5日窗口、双周调仓、给定成本模型）的证伪，不排除其他平滑周期或调仓频率下的不同结论。

### 下一步可证伪检验建议

- **[c8]**（置信度：`low`）后续可在更长的平滑窗口序列（如40日、60日）与不同调仓频率下系统检验换手—成本拖累的单调性，并对日内收益信号做行业与流动性中性化后再评估残差增量。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr` · 适用范围：扩展窗口与调仓频率的稳健性检验 · 边界限制：当前证据仅覆盖两个窗口与双周调仓，外推需新数据与新回测。
