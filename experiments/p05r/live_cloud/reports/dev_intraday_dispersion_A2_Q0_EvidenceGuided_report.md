# 开发集 2：日内收益离散度与偏离常态（源自 P05-Q 主题二 / 案例 B）（P05-R E_R 结构化研究报告）

> **研究问题**：动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交易的独立预测价值？请分析风格重叠、换手与真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_std(hfq_close / hfq_open - 1, 20), rolling_mean(rolling_std(hfq_close / hfq_open - 1, 20), 60)))`
- **反证表达式**：`rank(corr(abs(hfq_open / lag(hfq_close, 1) - 1), abs(hfq_close / hfq_open - 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 21 / 联合 79 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.99% |
| `bt.beta` | 1.00040 |
| `bt.excess_0x` | -1.16% |
| `bt.excess_1x` | -4.80% |
| `bt.excess_2x` | -8.30% |
| `bt.ir` | -0.44720 |
| `bt.sharpe` | 0.16920 |
| `bt.turnover` | 14.46690 |
| `challenge.causal_high_vol_ic` | -0.02308 |
| `challenge.causal_low_vol_ic` | -0.00465 |
| `challenge.corr_log_float_mv` | 0.00030 |
| `challenge.corr_low_turn60` | 0.03530 |
| `challenge.corr_mom_230_20` | 0.01350 |
| `challenge.corr_ret5` | -0.01410 |
| `challenge.corr_rolling_beta60` | -0.03510 |
| `challenge.corr_vol10` | -0.04780 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.92560 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 14.51000 |
| `challenge.mean_ic` | -0.00920 |
| `challenge.nw_t10` | -1.70800 |
| `main.causal_high_vol_ic` | -0.05179 |
| `main.causal_low_vol_ic` | -0.02322 |
| `main.corr_log_float_mv` | 0.03720 |
| `main.corr_low_turn60` | 0.00340 |
| `main.corr_mom_230_20` | -0.03980 |
| `main.corr_ret5` | 0.07780 |
| `main.corr_rolling_beta60` | 0.01620 |
| `main.corr_vol10` | 0.42440 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.95750 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.00700 |
| `main.full_ic` | -0.00004 |
| `main.implied_turnover` | 11.83000 |
| `main.mean_ic` | -0.03028 |
| `main.nw_t10` | -3.24390 |
| `main.partial_ic` | -0.02030 |
| `main.partial_t` | -3.68600 |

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

- **[c1]**（置信度：`medium`）个股日内收益离散度相对自身长期常态的偏离，可能刻画日内价格形成的不确定性与知情交易活跃度；当近期离散度显著高于自身常态时，可能伴随信息冲击或分歧加剧，并在短期出现过度反应后的反转或风险溢价补偿。
  - 依据：`main.mean_ic`、`main.full_ic` · 适用范围：中证500动态成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设仅给出机制方向，未在本次检验中获得支持；需区分反转与风险溢价两种解释。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且统计显著，方向与假设预期相反；分期看两个子区间均为负，且2025年子区间负向更强。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：主项信号全样本与分期 · 边界限制：负向显著仅说明该构造在当前样本中呈反向预测关系，不能据此断言存在可交易的多头收益。
- **[c3]**（置信度：`high`）在部分控制与完整控制后，主项残差IC仍为负；完整控制残差IC接近零且不显著，部分控制残差IC为负且显著，说明风格重叠不能解释主项负向关系，但完整控制后增量信息基本消失。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项残差检验 · 边界限制：残差检验依赖控制变量集合与线性/秩相关设定，未覆盖非线性或交互效应。
- **[c4]**（置信度：`high`）主项与波动率类风格存在明显正相关，与短期收益、动量、规模、换手及滚动贝塔的相关性较弱；因此该信号并非完全独立于波动率风格。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.corr_low_turn60`、`main.corr_rolling_beta60` · 适用范围：主项与常见风格因子的秩相关 · 边界限制：相关性为全样本静态度量，未刻画时变相关与条件相关。
- **[c5]**（置信度：`high`）主项组合在零成本、1倍与2倍交易成本下的超额收益均为负，且换手负担较高；成本上升使超额进一步恶化，表明该构造在扣除真实交易成本后不具备经济意义。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项回测组合 · 边界限制：成本假设为线性倍率近似，未纳入冲击成本与容量约束。

### 竞争解释与反证分析

- **[c6]**（置信度：`medium`）反证构造（开盘跳空绝对幅度与日内收益绝对幅度的滚动相关）的平均秩相关为负且不显著，反证语义判定为未知；该结果不能作为主项机制成立的独立支持，也不能排除主项负向关系由波动率风格暴露或短期反转等竞争性解释驱动。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：反证构造与竞争性解释 · 边界限制：反证语义为unknown，方向与显著性均不足以形成明确竞争性结论。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）程序化门禁裁决为rejects，主项未通过包括平均秩相关阈值、NW t阈值、分期方向一致、部分与完整控制残差、1倍与2倍成本超额在内的多项门禁；因此不能声称该信号通过全部检验或具备可交易独立预测价值。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：整体门禁结论 · 边界限制：门禁基于固定阈值与样本窗口，结论受评估窗口与样本分割影响。

### 下一步可证伪检验建议

- **[c8]**（置信度：`low`）后续可在更长样本与不同市场状态下检验该构造的方向稳定性，并引入非线性控制、行业中性化与更真实的冲击成本模型，以区分波动率风格暴露、短期反转与信息冲击机制。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`bt.turnover`、`main.days` · 适用范围：后续研究设计 · 边界限制：属于研究建议，尚未执行，不能作为当前结论的证据。
