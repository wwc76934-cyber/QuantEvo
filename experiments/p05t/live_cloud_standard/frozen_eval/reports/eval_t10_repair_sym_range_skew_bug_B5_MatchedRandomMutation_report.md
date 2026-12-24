# 诊断并修复错误实验：用截断收益代替上涨/下跌天数胜率差（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，前序错误实验试图衡量中期正收益天数占比与负收益天数占比的净胜率差，却错误写成了 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20`（混淆了收益幅度与天数占比且缺失负收益天数项）。请诊断该口径错误，构造严格基于示性函数 I(ret>0) 与 I(ret<0) 的正收益天数占比指标，并检验其独立预测价值与成本表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 60), 60))`
- **反证表达式**：`neutral(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 20), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 21 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.14% |
| `bt.beta` | 0.88050 |
| `bt.excess_0x` | -1.11% |
| `bt.excess_1x` | -3.74% |
| `bt.excess_2x` | -6.30% |
| `bt.ir` | -0.57010 |
| `bt.sharpe` | 0.25700 |
| `bt.turnover` | 10.39380 |
| `challenge.causal_high_vol_ic` | -0.01478 |
| `challenge.causal_low_vol_ic` | 0.00570 |
| `challenge.corr_log_float_mv` | 0.09440 |
| `challenge.corr_low_turn60` | -0.01970 |
| `challenge.corr_mom_230_20` | 0.03410 |
| `challenge.corr_ret5` | 0.24590 |
| `challenge.corr_rolling_beta60` | -0.02000 |
| `challenge.corr_vol10` | 0.07680 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.94040 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 12.76000 |
| `challenge.mean_ic` | 0.00064 |
| `challenge.nw_t10` | 0.09920 |
| `main.causal_high_vol_ic` | -0.01015 |
| `main.causal_low_vol_ic` | 0.00942 |
| `main.corr_log_float_mv` | 0.15580 |
| `main.corr_low_turn60` | -0.04550 |
| `main.corr_mom_230_20` | 0.18820 |
| `main.corr_ret5` | 0.13950 |
| `main.corr_rolling_beta60` | -0.05050 |
| `main.corr_vol10` | 0.07770 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.98080 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.76600 |
| `main.full_ic` | 0.01000 |
| `main.implied_turnover` | 4.19000 |
| `main.mean_ic` | 0.00459 |
| `main.nw_t10` | 0.61680 |
| `main.partial_ic` | 0.00254 |
| `main.partial_t` | 0.45400 |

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

- **[c1]**（置信度：`low`）以 60 日窗口内 I(ret>0) 的滚动均值构造的正收益天数占比指标，经行业中性化后，刻画的是个股收益路径的胜率持续性而非收益幅度，并假设其与未来 5 日收益存在独立于 corr_ret5 与波动状态的弱正向预测关系。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`main.corr_ret5`、`main.corr_vol10` · 适用范围：动态中证500成分股，2023-01-09 至 2025-12-23 评估窗口，60 日平滑、行业中性化口径。 · 边界限制：该假设在本评估窗口内未获统计显著支持，主项 IC 与残差 IC 均未达到常规显著性门槛，不能视为已证实。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60 日正收益天数占比，行业中性化）在评估窗口内的平均秩相关 IC 为正但数值很小，Newey-West t(10) 远低于 2；分期看 2023-2024 为正、2025 转为负，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项全样本与分期统计，样本覆盖接近全市场，评估天数约 717 日。 · 边界限制：仅反映秩相关预测力，不构成因果结论；分期符号翻转提示预测关系不稳定。
- **[c3]**（置信度：`high`）在控制 corr_ret5、波动等变量后，主项的部分控制残差 IC 与完整控制残差 IC 均为正但幅度很小，对应 t 值均未达到 2，说明独立增量预测力在统计上不显著。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项在给定控制变量集合下的残差 IC 检验。 · 边界限制：残差 IC 为正仅表示点估计方向，不能据此声称存在独立预测机制；控制变量集合的完备性亦有限。
- **[c4]**（置信度：`high`）回测层面，主项在零成本、1 倍与 2 倍交易成本下的超额收益均为负，换手率处于较高水平，年化收益与信息比率亦未显示正向成本后表现。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.beta` · 适用范围：动态中证500成分股组合回测，76 次调仓，评估窗口内。 · 边界限制：回测结果依赖调仓频率、成本假设与组合构建方式；负超额不能单独归因于信号本身。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项与 corr_ret5、corr_mom_230_20、corr_log_float_mv 等存在一定相关性，且与 corr_ret5 的相关性明显高于与波动类变量的相关性；因此其微弱的原始 IC 可能部分来自与短期收益/动量及规模因子的共同暴露，而非独立的胜率结构信息。
  - 依据：`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_rolling_beta60` · 适用范围：主项与候选控制变量的截面相关性诊断。 · 边界限制：相关性为线性/秩相关度量，不能排除非线性共同暴露；未做正式因子归因分解。
- **[c6]**（置信度：`medium`）反证口径（20 日窗口）的平均 IC 与 t 值同样接近零且方向为正但不显著，语义裁决为 unknown；这说明缩短窗口并未带来可辨识的增量信息，主项与反证口径的差异不足以支持“60 日平滑带来独立预测力”的解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.daily_rank_autocorr`、`main.daily_rank_autocorr` · 适用范围：主项与 20 日反证口径的对比诊断。 · 边界限制：反证语义裁决为 unknown，不能据此断言反证显著为正或显著为负；两口径窗口差异同时改变了平滑度与信息含量。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）本评估的程序化裁决为 rejects，历史七项门禁均未通过；因此不能声称该指标通过任何正向门禁，也不能声称其具备成本后正超额或稳定分期方向。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0 统一协议下的门禁裁决与回测边界。 · 边界限制：裁决基于 sealed_holdout 评估窗口与既定门禁阈值，结论受样本期与阈值设定约束。

### 下一步可证伪检验建议

- **[c8]**（置信度：`low`）后续可在更长样本与不同市场状态下，检验正收益天数占比与负收益天数占比的净胜率差（而非仅正收益占比）是否具有条件预测力，并检验其与短期反转、动量因子的正交化后增量信息。
  - 依据：`main.partial_ic`、`main.full_ic`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：指标构造改进与条件预测力的后续研究设计。 · 边界限制：属于研究建议，尚未在本次评估中实施或验证。
