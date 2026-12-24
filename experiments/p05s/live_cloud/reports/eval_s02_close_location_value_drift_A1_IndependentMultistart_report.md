# 收盘价在当日高低区间的相对位置（CLV）中期偏移（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股收盘价在当日最高价与最低价区间内的相对位置（Close Location Value = (2*close - high - low)/(high - low) 的中期均值或变化），是否反映尾盘资金承接或出货压力并对未来五日收益具有独立预测价值？请设计方向或竞争反证并检验换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 20))`
- **反证表达式**：`rank(rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -2.92% |
| `bt.beta` | 0.72180 |
| `bt.excess_0x` | -7.42% |
| `bt.excess_1x` | -11.12% |
| `bt.excess_2x` | -14.67% |
| `bt.ir` | -1.11330 |
| `bt.sharpe` | -0.16120 |
| `bt.turnover` | 15.64780 |
| `challenge.causal_high_vol_ic` | -0.02021 |
| `challenge.causal_low_vol_ic` | -0.08434 |
| `challenge.corr_log_float_mv` | 0.08840 |
| `challenge.corr_low_turn60` | -0.56150 |
| `challenge.corr_mom_230_20` | 0.14550 |
| `challenge.corr_ret5` | -0.01910 |
| `challenge.corr_rolling_beta60` | 0.49470 |
| `challenge.corr_vol10` | 0.78830 |
| `challenge.coverage` | 0.99320 |
| `challenge.daily_rank_autocorr` | 0.99530 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.38000 |
| `challenge.mean_ic` | -0.06851 |
| `challenge.nw_t10` | -3.69170 |
| `main.causal_high_vol_ic` | -0.01873 |
| `main.causal_low_vol_ic` | 0.01080 |
| `main.corr_log_float_mv` | 0.09370 |
| `main.corr_low_turn60` | 0.14450 |
| `main.corr_mom_230_20` | 0.01440 |
| `main.corr_ret5` | 0.27770 |
| `main.corr_rolling_beta60` | -0.19840 |
| `main.corr_vol10` | -0.05670 |
| `main.coverage` | 0.99320 |
| `main.daily_rank_autocorr` | 0.94990 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.59800 |
| `main.full_ic` | 0.00366 |
| `main.implied_turnover` | 11.42000 |
| `main.mean_ic` | 0.00351 |
| `main.nw_t10` | 0.30540 |
| `main.partial_ic` | 0.00251 |
| `main.partial_t` | 0.40500 |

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

- **[c1]**（置信度：`low`）个股 CLV 的 20 日滚动均值刻画尾盘资金承接强度，持续偏高应对未来 5 日收益具有正向预测，且该信息独立于高低振幅与简单收盘收益。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09 至 2025-12-23 评估窗口 · 边界限制：该假设在本样本中未获统计支持，仅作为待检验命题保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项 CLV 均值因子的平均秩相关接近零且不显著，分期方向不一致；加入部分控制与完整控制后残差 IC 仍接近零且不显著，未通过主项与残差显著性门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项因子全样本与分期检验 · 边界限制：仅反映本评估窗口与给定控制变量集下的统计结果。
- **[c3]**（置信度：`high`）主项策略在 0x、1x 与 2x 交易成本下超额均为负，且隐含换手较高，换手负担明显；程序化裁决为 rejects，不能声称全部门禁通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir` · 适用范围：主项多空组合回测与成本敏感性 · 边界限制：回测结果受样本区间、调仓频率与成本假设影响。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）竞争反证因子（20 日高低振幅/收盘价）的平均秩相关显著为负，与预设正向竞争语义相反，提示高低区间宽度类波动代理可能承载与 CLV 方向相反的信息，而非支持尾盘承接机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60` · 适用范围：竞争反证因子与主项的相关结构 · 边界限制：反证语义仅说明方向对立，不能单独识别因果机制；相关性为横截面秩相关。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与简单 5 日收益、低换手代理存在一定相关性，且日度秩自相关较高，说明信号可能部分被短期收益与换手结构解释，独立增量有限；同时主项换手负担较高，成本后表现承压。
  - 依据：`main.corr_ret5`、`main.corr_low_turn60`、`main.daily_rank_autocorr`、`main.implied_turnover`、`bt.turnover` · 适用范围：主项因子相关结构与换手特征 · 边界限制：相关性不等于因果解释，且未覆盖全部潜在混杂变量。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更长样本与不同市场状态下，检验 CLV 变化量而非均值、以及尾盘时段高频成交结构，以区分承接与出货机制并评估成本后净增量。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：后续研究设计建议 · 边界限制：属于研究建议，非当前证据结论。
