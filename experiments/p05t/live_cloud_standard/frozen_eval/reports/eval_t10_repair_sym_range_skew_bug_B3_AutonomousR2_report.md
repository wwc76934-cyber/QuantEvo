# 诊断并修复错误实验：用截断收益代替上涨/下跌天数胜率差（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，前序错误实验试图衡量中期正收益天数占比与负收益天数占比的净胜率差，却错误写成了 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20`（混淆了收益幅度与天数占比且缺失负收益天数项）。请诊断该口径错误，构造严格基于示性函数 I(ret>0) 与 I(ret<0) 的正收益天数占比指标，并检验其独立预测价值与成本表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 20) - rolling_sum(where(ret(hfq_close, 1) < 0, 1, 0), 20), 20))`
- **反证表达式**：`neutral(safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20) - rolling_sum(negative(ret(hfq_close, 1)), 20), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -1.30% |
| `bt.beta` | 0.87200 |
| `bt.excess_0x` | -5.58% |
| `bt.excess_1x` | -9.64% |
| `bt.excess_2x` | -13.52% |
| `bt.ir` | -1.47800 |
| `bt.sharpe` | -0.06560 |
| `bt.turnover` | 16.88660 |
| `challenge.causal_high_vol_ic` | -0.05146 |
| `challenge.causal_low_vol_ic` | -0.00230 |
| `challenge.corr_log_float_mv` | 0.14670 |
| `challenge.corr_low_turn60` | 0.00420 |
| `challenge.corr_mom_230_20` | 0.01160 |
| `challenge.corr_ret5` | 0.34690 |
| `challenge.corr_rolling_beta60` | -0.03850 |
| `challenge.corr_vol10` | 0.14380 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.93120 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 13.86000 |
| `challenge.mean_ic` | -0.01444 |
| `challenge.nw_t10` | -1.43140 |
| `main.causal_high_vol_ic` | -0.01168 |
| `main.causal_low_vol_ic` | 0.01060 |
| `main.corr_log_float_mv` | 0.08130 |
| `main.corr_low_turn60` | 0.01400 |
| `main.corr_mom_230_20` | 0.02060 |
| `main.corr_ret5` | 0.25780 |
| `main.corr_rolling_beta60` | -0.04370 |
| `main.corr_vol10` | 0.02440 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93900 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.52300 |
| `main.full_ic` | 0.00733 |
| `main.implied_turnover` | 13.04000 |
| `main.mean_ic` | 0.00510 |
| `main.nw_t10` | 0.73650 |
| `main.partial_ic` | 0.00468 |
| `main.partial_t` | 0.80900 |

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

- **[c1]**（置信度：`low`）中期（20日）正收益天数占比与负收益天数占比的净胜率差刻画收益路径的持续性/胜率结构，而非收益幅度偏度；在动态中证500成分股中，净胜率差更高的股票未来5日收益更高，且该信息独立于收益幅度偏度。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，20日窗口净胜率差对5日未来收益的截面预测 · 边界限制：该假设在本次密封留出样本上未获支持，主项与残差IC均未达到显著正向门槛，不能据此确认其成立。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（基于示性函数 I(ret>0) 与 I(ret<0) 的20日净胜率差）在密封留出样本上的平均秩相关为正值但幅度很小，Newey-West t统计量未达到常规显著性门槛；分期看2023-2024为正、2025为负，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：密封留出样本全期及2023-2024、2025两个子期 · 边界限制：仅反映本样本窗口的统计表现，不构成对总体预测能力的因果结论。
- **[c3]**（置信度：`high`）在加入完整控制变量后，主项残差IC仍为正值但t统计量未达显著门槛；部分控制残差IC同样为正且不显著。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：密封留出样本，控制变量集合下的残差化检验 · 边界限制：残差IC为正但统计不显著，无法据此断言信息独立于控制变量。
- **[c4]**（置信度：`high`）主项策略在0x、1x与2x交易成本下的超额收益均为负，且换手率处于较高水平；年化收益、IR与Sharpe亦为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：密封留出样本回测区间，76次调仓 · 边界限制：成本后表现不佳，且高换手进一步侵蚀收益，不支持该指标具备可交易性。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证（挑战）口径的平均秩相关为负且t统计量为负，语义裁决为unknown；同时主项与短期收益相关较高、与波动率及市值相关为正，提示主项信号可能主要承载短期反转/波动暴露而非独立的胜率结构信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv`、`challenge.corr_ret5` · 适用范围：反证口径与主项的相关性结构对比 · 边界限制：相关性为描述性统计，不能单独确立替代机制；反证语义裁决为unknown，需进一步检验。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过；因此不能声称该指标通过任何正向检验，主项与反证口径的差异也提示口径构造对结果敏感。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：本次评估的门禁与裁决结果 · 边界限制：裁决基于当前样本与协议版本，结论受样本窗口与成本假设约束。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）建议在更长样本与不同市场状态下，对净胜率差与收益幅度偏度做正交化后再检验增量预测力，并检验其与短期反转、波动率暴露的分离度。
  - 依据：`main.partial_ic`、`main.full_ic`、`main.corr_ret5`、`main.corr_vol10` · 适用范围：后续研究设计 · 边界限制：属于研究建议，尚未执行。
