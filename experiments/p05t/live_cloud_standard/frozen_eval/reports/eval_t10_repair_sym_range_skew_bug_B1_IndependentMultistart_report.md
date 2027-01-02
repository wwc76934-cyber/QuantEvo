# 诊断并修复错误实验：用截断收益代替上涨/下跌天数胜率差（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，前序错误实验试图衡量中期正收益天数占比与负收益天数占比的净胜率差，却错误写成了 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20`（混淆了收益幅度与天数占比且缺失负收益天数项）。请诊断该口径错误，构造严格基于示性函数 I(ret>0) 与 I(ret<0) 的正收益天数占比指标，并检验其独立预测价值与成本表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 20) - rolling_sum(where(ret(hfq_close, 1) < 0, 1, 0), 20), 20))`
- **反证表达式**：`rank(safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20) - rolling_sum(negative(ret(hfq_close, 1)), 20), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -2.15% |
| `bt.beta` | 0.86140 |
| `bt.excess_0x` | -6.34% |
| `bt.excess_1x` | -10.42% |
| `bt.excess_2x` | -14.32% |
| `bt.ir` | -1.13850 |
| `bt.sharpe` | -0.10420 |
| `bt.turnover` | 17.08440 |
| `challenge.causal_high_vol_ic` | -0.07701 |
| `challenge.causal_low_vol_ic` | -0.01400 |
| `challenge.corr_log_float_mv` | 0.16410 |
| `challenge.corr_low_turn60` | -0.02140 |
| `challenge.corr_mom_230_20` | 0.00970 |
| `challenge.corr_ret5` | 0.42770 |
| `challenge.corr_rolling_beta60` | 0.00080 |
| `challenge.corr_vol10` | 0.21170 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.93140 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 14.03000 |
| `challenge.mean_ic` | -0.02956 |
| `challenge.nw_t10` | -2.18720 |
| `main.causal_high_vol_ic` | -0.02807 |
| `main.causal_low_vol_ic` | 0.00188 |
| `main.corr_log_float_mv` | 0.10150 |
| `main.corr_low_turn60` | 0.00930 |
| `main.corr_mom_230_20` | 0.02590 |
| `main.corr_ret5` | 0.32450 |
| `main.corr_rolling_beta60` | -0.03730 |
| `main.corr_vol10` | 0.05340 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93860 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.39500 |
| `main.full_ic` | 0.00688 |
| `main.implied_turnover` | 13.30000 |
| `main.mean_ic` | -0.00551 |
| `main.nw_t10` | -0.59770 |
| `main.partial_ic` | 0.00397 |
| `main.partial_t` | 0.66800 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，以示性函数 I(ret>0) 与 I(ret<0) 构造的过去20日正负收益天数占比净胜率差，刻画短期价格路径的胜率结构而非收益幅度，并假设其与未来5日收益正相关且预测力独立于同期收益幅度偏度。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，20日回看、5日预测窗口，2023-01-09至2025-12-23样本外评估窗口 · 边界限制：该假设在本轮程序化检验中未获支持，仅作为待检验命题保留，不能视为已成立结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项示性函数口径的净胜率差在评估窗口内平均秩相关为负且绝对值很小，Newey-West t 统计量未达显著水平，分期方向不一致（2023-2024 为正、2025 为负），未通过主项 IC 与显著性门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项指标，全样本外评估窗口，717个交易日，覆盖率完整 · 边界限制：仅反映该口径在该样本与窗口下的秩相关信息，不构成对胜率结构经济含义的否定。
- **[c3]**（置信度：`high`）在控制同期收益幅度等变量后，主项的全控制残差 IC 与部分控制残差 IC 均为正但数值很小，对应 t 统计量均未达到显著性门槛，说明独立于收益幅度的增量预测力在本样本中未获统计确认。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项指标的部分控制与全控制残差检验 · 边界限制：残差 IC 为正但 t 值不足，不能据此断言存在稳定的独立预测力，也不能断言完全不存在。
- **[c4]**（置信度：`high`）主项组合在零成本、1倍与2倍交易成本下的超额收益均为负，且换手率处于较高水平，成本上升进一步扩大负超额，未通过成本门禁。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项组合回测，76次调仓，评估窗口内 · 边界限制：回测结果依赖调仓频率与成本假设设定，换手率偏高是负超额的直接放大因素。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证口径（以收益幅度正负求和替代示性函数天数占比）的平均秩相关为负且 Newey-West t 统计量显著为负，与假设预期的正向增量方向相反；其语义裁决为 unknown，不能作为对主项假设的支持性证据，反而提示该指标族与未来收益的关系可能由收益幅度成分而非天数占比结构驱动。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`main.corr_ret5` · 适用范围：反证口径与主项口径的对照，评估窗口内 · 边界限制：反证语义裁决为 unknown，方向与预期不符，仅构成竞争性解释线索，不足以单独确立机制归因。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）主项与反证口径均与同期5日收益存在较高相关性，且日度秩自相关处于高位，指标可能主要承载短期收益幅度与持续性信息；同时程序化裁决为 rejects，历史七项门禁全部未通过，因此不能声称任何门禁通过或存在稳健独立预测价值。
  - 依据：`main.corr_ret5`、`challenge.corr_ret5`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：主项与反证口径的相关性结构与门禁结果 · 边界限制：相关性高仅说明信息重叠，不直接证明因果；门禁未通过限制了结论的外推范围。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长样本或不同市场状态下，对示性函数净胜率差做收益幅度中性化处理，并检验其在低换手约束下的增量预测力与成本后表现，以区分天数占比结构与收益幅度成分的贡献。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_1x` · 适用范围：后续研究设计建议 · 边界限制：属于待验证方向，当前证据不支持其必然有效。
