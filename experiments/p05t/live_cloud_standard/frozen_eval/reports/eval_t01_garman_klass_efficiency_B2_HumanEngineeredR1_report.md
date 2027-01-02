# K线实体绝对涨跌幅占当日总振幅之比（日内趋势纯度）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期日内收盘开盘实体绝对变动 |close-open| 与当日最高最低总振幅 (high-low) 之比（衡量价格运行是有序单边趋势还是上下影线剧烈震荡），在控制传统波动率与短期反转后，是否对未来五日超额收益具有独立预测能力？请设计竞争反证并评估双周真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 60))`
- **反证表达式**：`neutral(rolling_mean(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 20 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.73% |
| `bt.beta` | 1.06120 |
| `bt.excess_0x` | -0.72% |
| `bt.excess_1x` | -3.21% |
| `bt.excess_2x` | -5.63% |
| `bt.ir` | -0.41730 |
| `bt.sharpe` | 0.24250 |
| `bt.turnover` | 9.75220 |
| `challenge.causal_high_vol_ic` | 0.00659 |
| `challenge.causal_low_vol_ic` | -0.00966 |
| `challenge.corr_log_float_mv` | -0.08080 |
| `challenge.corr_low_turn60` | -0.09620 |
| `challenge.corr_mom_230_20` | -0.10920 |
| `challenge.corr_ret5` | -0.01280 |
| `challenge.corr_rolling_beta60` | 0.13940 |
| `challenge.corr_vol10` | 0.19820 |
| `challenge.coverage` | 0.98050 |
| `challenge.daily_rank_autocorr` | 0.94400 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 12.11000 |
| `challenge.mean_ic` | -0.00565 |
| `challenge.nw_t10` | -1.02560 |
| `main.causal_high_vol_ic` | 0.00808 |
| `main.causal_low_vol_ic` | -0.01562 |
| `main.corr_log_float_mv` | -0.12640 |
| `main.corr_low_turn60` | -0.15610 |
| `main.corr_mom_230_20` | -0.17990 |
| `main.corr_ret5` | -0.01440 |
| `main.corr_rolling_beta60` | 0.23720 |
| `main.corr_vol10` | 0.14200 |
| `main.coverage` | 0.98050 |
| `main.daily_rank_autocorr` | 0.98350 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.28100 |
| `main.full_ic` | 0.00134 |
| `main.implied_turnover` | 3.67000 |
| `main.mean_ic` | -0.00977 |
| `main.nw_t10` | -1.29750 |
| `main.partial_ic` | -0.00078 |
| `main.partial_t` | -0.18000 |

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

- **[c1]**（置信度：`low`）个股中期（60日）日内实体占振幅比例衡量价格运行的有序单边程度，高比例对应趋势有序与信息驱动，低比例对应上下影线剧烈震荡与噪声主导；该结构在行业中性化并剥离波动率风格后，对5日超额收益应具独立正向预测力，且60日平滑应显著降低换手并收窄成本拖累。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，60日平滑主项，行业中性化后对5日超额收益的横截面预测 · 边界限制：该假设在本样本中未获支持：主项IC与残差IC均未达正向显著，换手与成本拖累未收窄至可接受水平。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60日平滑实体占振幅比例）在评估窗口内的平均秩相关为负且不显著，Newey-West t统计量亦为负；分阶段看，2023-2024与2025两个子区间方向均未呈现稳定正向。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号在全样本与两个子区间内的秩相关及显著性 · 边界限制：仅反映本评估窗口与当前样本切分，不能外推至其他市场状态或更长历史。
- **[c3]**（置信度：`high`）在部分控制与完整控制（含传统波动率与短期反转等）后，主项残差IC均未呈现正向显著，完整控制残差t统计量虽为正但远低于常规显著性门槛；因此无法确认该结构在剥离波动率与短期反转后具有独立预测力。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项在部分控制与完整控制回归下的残差IC与t统计量 · 边界限制：控制变量集合由协议固定，未覆盖所有潜在风格因子；残差IC不显著不等于严格证明零效应。
- **[c4]**（置信度：`high`）回测显示主项在零成本、1倍与2倍交易成本下的超额收益均为负，换手水平较高，成本上升进一步扩大负超额；因此“1倍费后超额转正或成本拖累大幅收窄”的预期未获实现。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项双周调仓回测在0x/1x/2x成本假设下的超额与换手 · 边界限制：回测基于协议设定的成本模型与调仓频率，实际交易冲击与容量约束可能使成本更高。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（20日平滑版本）的平均秩相关与t统计量同样为负且不显著，未呈现预期正向稳健性；结合主项与反证项在波动率、短期反转、动量与低换手因子上的相关性结构，观测到的弱信号更可能由波动率/换手等风格暴露或噪声主导，而非有序单边趋势的独立信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_ret5` · 适用范围：主项与20日反证项的方向一致性及其与常见风格因子的相关性 · 边界限制：相关性结构仅提示风格混杂的可能，不能单独确立因果机制；反证语义判定为unknown，需更多对照设计。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过；主项与反证项在覆盖度、日度秩自相关与隐含换手上虽有可计算性，但预测力、残差显著性与成本后超额均未达标，故本结论不支持将该结构作为独立正向预测因子使用。
  - 依据：`main.coverage`、`main.daily_rank_autocorr`、`main.implied_turnover`、`challenge.coverage`、`challenge.daily_rank_autocorr`、`challenge.implied_turnover` · 适用范围：协议门禁裁决与可计算性/稳定性指标 · 边界限制：门禁未通过仅针对当前协议与样本窗口；不排除在更长历史、不同市场状态或不同构造下存在条件性效应。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长历史与不同市场状态下检验该结构是否存在条件性预测力，并设计更严格的安慰剂/负对照与风格中性化对照，以区分噪声主导与真实有序趋势信息。
  - 依据：`main.days`、`challenge.days`、`main.nw_t10`、`challenge.nw_t10` · 适用范围：未来研究设计建议 · 边界限制：属于研究建议，非当前证据支持的结论。
