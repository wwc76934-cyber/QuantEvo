# 换手率相对自身中长期中枢的突发异动偏离（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期换手率相对自身长期常态中枢的异常放大（关注度突发冲击）或极度萎缩，在剥离静态低换手因子（low_turn60）与市值暴露后，是否仍对未来五日收益具有可交易的独立预测力？请设计区分“换手率静态水平”与“换手率突发异常”的反证，并严格评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(turn, rolling_mean(turn, 60)) - 1)`
- **反证表达式**：`rank(-rolling_mean(turn, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.14% |
| `bt.beta` | 1.02350 |
| `bt.excess_0x` | -3.50% |
| `bt.excess_1x` | -8.57% |
| `bt.excess_2x` | -13.39% |
| `bt.ir` | -0.83370 |
| `bt.sharpe` | -0.00570 |
| `bt.turnover` | 20.82340 |
| `challenge.causal_high_vol_ic` | -0.02280 |
| `challenge.causal_low_vol_ic` | 0.06633 |
| `challenge.corr_log_float_mv` | 0.07820 |
| `challenge.corr_low_turn60` | 1.00000 |
| `challenge.corr_mom_230_20` | -0.09380 |
| `challenge.corr_ret5` | 0.03290 |
| `challenge.corr_rolling_beta60` | -0.52220 |
| `challenge.corr_vol10` | -0.48700 |
| `challenge.coverage` | 0.99370 |
| `challenge.daily_rank_autocorr` | 0.99970 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 0.34000 |
| `challenge.mean_ic` | 0.04432 |
| `challenge.nw_t10` | 2.48540 |
| `main.causal_high_vol_ic` | -0.06711 |
| `main.causal_low_vol_ic` | -0.01341 |
| `main.corr_log_float_mv` | 0.02120 |
| `main.corr_low_turn60` | 0.11140 |
| `main.corr_mom_230_20` | -0.06330 |
| `main.corr_ret5` | 0.28490 |
| `main.corr_rolling_beta60` | -0.04590 |
| `main.corr_vol10` | 0.21380 |
| `main.coverage` | 0.99370 |
| `main.daily_rank_autocorr` | 0.67000 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.53400 |
| `main.full_ic` | -0.00634 |
| `main.implied_turnover` | 17.83000 |
| `main.mean_ic` | -0.02666 |
| `main.nw_t10` | -3.00720 |
| `main.partial_ic` | -0.01724 |
| `main.partial_t` | -3.46900 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）研究假设：个股当日换手率相对自身过去60日换手率中枢的异常放大（关注度突发冲击）在剥离静态低换手水平与市值暴露后，仍对未来5日收益具有正向独立预测力，且该异动偏离应覆盖或强于静态低换手水平的预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，未来5日收益，剥离low_turn60与市值暴露后的残差预测力 · 边界限制：该假设在本样本中未获支持，主项与残差方向均为负，需在更广股票池或不同换手窗口下重新检验。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（换手率相对60日中枢的异常放大）在样本期内平均秩相关为负且统计显著，方向与假设相反；分期看两个子区间均为负，且后一子区间负向更强。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：2023-01-09至2025-12-23评估窗口，动态中证500成分股 · 边界限制：仅覆盖单一市场与单一换手窗口，未检验其他异常定义（如短期波动调整后换手）。
- **[c3]**（置信度：`high`）在控制静态低换手水平与市值后，主项的部分控制残差与完整控制残差IC均为负，完整控制残差t统计量未达显著正向门槛；控制后预测力未转正，说明静态低换手与市值暴露不能解释主项负向表现。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：剥离low_turn60与log_float_mv后的残差IC检验 · 边界限制：残差检验依赖线性控制设定，未排除非线性或交互效应。
- **[c4]**（置信度：`high`）主项组合在零成本、1倍与2倍交易成本下的超额收益均为负，且随成本上升进一步恶化；组合换手负担高，隐含换手显著高于对照项，成本敏感性构成主要拖累。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：76次调仓、2023-01至2025-12的回测边界 · 边界限制：成本模型为线性冲击假设，未刻画容量约束与冲击非线性。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义（竞争性对照）显示：静态低换手水平对照项的平均秩相关显著为正，且方向与预期一致，说明样本期内静态低换手水平而非换手突发异常承载了正向预测信息；主项与对照项的相关性为正但不高，二者并非同一信号。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：竞争性反证语义判定，独立于历史七门参考 · 边界限制：对照项在后期子区间显著性减弱，其正向信息可能集中于前期；反证语义仅判定方向一致性，不等同于增量显著性。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项日度秩自相关明显低于对照项，信号稳定性较弱；主项与短期收益、波动率存在一定相关性，与滚动贝塔呈弱负相关，提示其暴露部分来自短期反转与波动结构而非纯关注度冲击。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_rolling_beta60` · 适用范围：信号相关结构与稳定性诊断 · 边界限制：相关性为全样本静态估计，未做时变分解。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续检验应把换手异常拆分为正向突发与极度萎缩两个方向分别建模，并采用非线性控制与分行业中性化，检验是否存在被平均效应掩盖的条件性正向预测力。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：方向拆分与条件性检验设计 · 边界限制：属研究设计建议，尚无样本外验证结果。
