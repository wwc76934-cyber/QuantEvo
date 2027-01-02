# 长上影线抛压假说 vs 无方向总振幅竞争解释（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期平均上影线占比（(high - emax(open, close)) / (high - low)）是否真正反映上方套牢盘抛压，还是仅仅等价于无方向高波动效应？请必须构造对称下影线占比或无方向振幅作为竞争反证并给出清晰判别。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 20))`
- **反证表达式**：`rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.67% |
| `bt.beta` | 0.86970 |
| `bt.excess_0x` | -1.10% |
| `bt.excess_1x` | -5.09% |
| `bt.excess_2x` | -8.92% |
| `bt.ir` | -0.59440 |
| `bt.sharpe` | 0.17850 |
| `bt.turnover` | 15.86110 |
| `challenge.causal_high_vol_ic` | 0.01120 |
| `challenge.causal_low_vol_ic` | 0.02342 |
| `challenge.corr_log_float_mv` | -0.01690 |
| `challenge.corr_low_turn60` | 0.29590 |
| `challenge.corr_mom_230_20` | 0.00550 |
| `challenge.corr_ret5` | -0.03180 |
| `challenge.corr_rolling_beta60` | -0.31550 |
| `challenge.corr_vol10` | -0.34980 |
| `challenge.coverage` | 0.99320 |
| `challenge.daily_rank_autocorr` | 0.95450 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 10.39000 |
| `challenge.mean_ic` | 0.02040 |
| `challenge.nw_t10` | 1.97160 |
| `main.causal_high_vol_ic` | 0.01943 |
| `main.causal_low_vol_ic` | 0.00216 |
| `main.corr_log_float_mv` | -0.11140 |
| `main.corr_low_turn60` | 0.09890 |
| `main.corr_mom_230_20` | -0.11420 |
| `main.corr_ret5` | -0.05950 |
| `main.corr_rolling_beta60` | -0.02990 |
| `main.corr_vol10` | -0.00950 |
| `main.coverage` | 0.99320 |
| `main.daily_rank_autocorr` | 0.94970 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.47100 |
| `main.full_ic` | 0.00179 |
| `main.implied_turnover` | 11.43000 |
| `main.mean_ic` | 0.00642 |
| `main.nw_t10` | 0.84520 |
| `main.partial_ic` | 0.00378 |
| `main.partial_t` | 0.98100 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）若中期平均上影线占比刻画上方套牢盘抛压，则其横截面排名应对未来5日收益呈负向预测，且该方向应与对称下影线占比的预测方向相反；若二者同号且可被无方向振幅解释，则方向信息不成立。
  - 依据：`main.mean_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，20日滚动窗口，未来5日收益横截面预测 · 边界限制：该假设的判别依赖主项与反证项的符号对比，而反证语义裁决为unknown，无法据此确认方向性。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（上影线占比排名）的平均秩相关IC为正但幅度很小，NW t(10)未达常规显著阈值；分年度子区间IC方向一致为正但均不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：2023-01-09至2025-12-23密封留出样本，717个交易日 · 边界限制：仅反映主项自身预测力，不构成对上影线方向性含义的因果判断。
- **[c3]**（置信度：`high`）在完整控制变量回归后，主项残差IC接近于零且t值远低于2；部分控制残差IC与t值同样未达显著，说明主项预测力在控制已知风格与波动因子后基本消失。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：同一留出样本，控制变量含波动、换手、动量、规模与beta等 · 边界限制：残差IC不显著不等于证明主项完全无信息，仅说明在给定控制集下增量解释有限。
- **[c4]**（置信度：`high`）主项组合在0x、1x、2x交易成本下的超额收益均为负，且随成本上升而更负；组合换手较高，IR为负，Sharpe为正但幅度有限。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：76次调仓、2023-01-16至2025-12-22执行区间的回测 · 边界限制：回测结果受调仓频率与成本假设影响，不能直接外推至其他持有期或交易成本结构。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）对称下影线占比反证项的平均秩相关IC为正且NW t(10)接近显著阈值，与主项同号而非相反；其与低换手、波动等因子的相关结构提示该信号可能更多承载无方向高波动/换手信息，而非上方套牢盘的方向性抛压。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`challenge.corr_vol10`、`challenge.corr_rolling_beta60`、`main.corr_low_turn60`、`main.corr_vol10` · 适用范围：同一留出样本的反证项与因子相关分析 · 边界限制：反证语义裁决为unknown，且反证项在2025子区间IC明显衰减，竞争解释尚未被决定性证实。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，主项IC、NW t值、部分与完整控制残差、成本后超额等多项门槛未通过，因此不能声称主假设获得验证；同时反证语义裁决为unknown，方向性判别证据不充分。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：E_T-1.0统一协议下的门禁与反证语义结果 · 边界限制：门禁未通过仅否定当前设定下的可交易显著性，不排除其他窗口、持有期或非线性构造下存在弱信号。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同持有期下，构造上影线与下影线的对称差分或方向净额指标，并以无方向振幅作为基准做增量回归，检验方向信息是否在控制振幅后仍存在。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.corr_vol10`、`challenge.corr_vol10` · 适用范围：方法学建议，非当前样本结论 · 边界限制：需重新进行前缀因果性与留出样本验证，避免在同一留出集上反复调参。
