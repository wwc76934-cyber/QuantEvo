# 中期动量的正收益天数一致性（温水煮青蛙效应）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期（如 20 至 60 日）累计涨跌幅结合日度正收益天数占比所刻画的“温水煮青蛙”式平滑连续上涨特征，与少数交易日暴涨驱动的跳跃式动量相比，是否具有更优的未来五日风险调整预测力？请设计反证并评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(ret(hfq_close, 20), rolling_sum(abs(ret(hfq_close, 1)), 20)) * (1 - emin(safe_div(rolling_sum(ret(hfq_close, 1) * ret(hfq_close, 1), 20), emax(rolling_sum(ret(hfq_close, 1), 20) * rolling_sum(ret(hfq_close, 1), 20), 0.0001)), 1)))`
- **反证表达式**：`rank(safe_div(ret(hfq_close, 20), rolling_sum(abs(ret(hfq_close, 1)), 20)) * emin(safe_div(rolling_sum(ret(hfq_close, 1) * ret(hfq_close, 1), 20), emax(rolling_sum(ret(hfq_close, 1), 20) * rolling_sum(ret(hfq_close, 1), 20), 0.0001)), 1) * (1 - emin(safe_div(delta(turn, 20), emax(rolling_mean(turn, 20), 0.0001)), 1)))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.01% |
| `bt.beta` | 0.92680 |
| `bt.excess_0x` | -0.17% |
| `bt.excess_1x` | -4.78% |
| `bt.excess_2x` | -9.17% |
| `bt.ir` | -0.43960 |
| `bt.sharpe` | 0.17850 |
| `bt.turnover` | 18.15350 |
| `challenge.causal_high_vol_ic` | -0.04738 |
| `challenge.causal_low_vol_ic` | 0.00678 |
| `challenge.corr_log_float_mv` | 0.11620 |
| `challenge.corr_low_turn60` | 0.04070 |
| `challenge.corr_mom_230_20` | 0.00180 |
| `challenge.corr_ret5` | 0.22000 |
| `challenge.corr_rolling_beta60` | -0.05250 |
| `challenge.corr_vol10` | 0.11750 |
| `challenge.coverage` | 0.99790 |
| `challenge.daily_rank_autocorr` | 0.78550 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 19.32000 |
| `challenge.mean_ic` | -0.00659 |
| `challenge.nw_t10` | -0.66600 |
| `main.causal_high_vol_ic` | -0.06666 |
| `main.causal_low_vol_ic` | -0.00450 |
| `main.corr_log_float_mv` | 0.13930 |
| `main.corr_low_turn60` | -0.01540 |
| `main.corr_mom_230_20` | 0.01730 |
| `main.corr_ret5` | 0.37100 |
| `main.corr_rolling_beta60` | 0.00380 |
| `main.corr_vol10` | 0.17260 |
| `main.coverage` | 0.99790 |
| `main.daily_rank_autocorr` | 0.80460 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.96700 |
| `main.full_ic` | 0.00468 |
| `main.implied_turnover` | 17.08000 |
| `main.mean_ic` | -0.01985 |
| `main.nw_t10` | -1.91480 |
| `main.partial_ic` | -0.00437 |
| `main.partial_t` | -0.70500 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，由高路径效率与低跳跃集中度刻画的“温水煮青蛙”式平滑连续上涨，其未来5日风险调整收益应优于少数暴涨日驱动的跳跃式动量，因为前者对应持续信息流与低分歧，后者更易反转且交易成本更高。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.turnover` · 适用范围：动态中证500成分股，20日回看、未来5日预测窗口，2023-01-09至2025-12-23 sealed holdout · 边界限制：该假设在本样本中未获支持，主项IC方向为负且不显著，需在更宽样本或不同市场状态下重新检验。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平滑上涨因子的平均秩相关为负且未达常规显著性阈值，NW t(10)亦为负；分期看两个子期方向均为负，2025年子期负向更明显。加入完整控制变量后残差IC转为正值但t值不足2，部分控制残差IC仍为负且不显著，说明主项预测力整体不稳健。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项因子在全样本与分期、部分/完整控制残差下的表现 · 边界限制：残差IC符号在部分控制与完整控制之间不一致，且均未达到显著性门槛，不能据此断言存在稳定的增量预测力。
- **[c3]**（置信度：`high`）主项组合在无成本、1倍与2倍交易成本下的超额收益均为负，且随成本上升而恶化；组合换手水平很高，隐含换手与实现换手均处于高位，换手负担显著侵蚀了本已为负的毛超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项组合回测边界内的成本敏感性与换手特征 · 边界限制：高换手与负超额并存，无法区分是信号本身无效还是成本结构主导，需结合低换手约束版本进一步检验。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义设定为竞争性检验且预期方向为负，但反证因子观测到的平均秩相关为负且NW t(10)为负、未达显著，语义裁决为unknown；因此无法把主项失效归因于被反证因子所代表的替代机制，也不能排除主项与反证共同受同一风格暴露驱动的可能。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10` · 适用范围：反证因子与主项因子的竞争性语义比较 · 边界限制：反证语义裁决为unknown，竞争性解释的证据强度有限，需补充正交化与分域检验。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与反证因子均与短期收益、波动率及市值等风格暴露存在明显相关，且日度秩自相关较高，说明因子排序在时间上高度持续，可能使IC估计受风格漂移与重叠窗口影响；此外程序化裁决为rejects，历史七项门禁全部未通过，不能声称任何门禁通过。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.daily_rank_autocorr`、`challenge.corr_ret5`、`challenge.corr_vol10` · 适用范围：因子暴露结构与统计稳健性边界 · 边界限制：高自相关与风格相关可能放大或掩盖真实信号，需用正交化与更长样本窗口复核。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应构造低换手约束下的平滑上涨因子版本，并在正交化短期反转、波动率与市值暴露后，检验其残差IC与成本后超额是否转正；同时用分域与子期稳定性检验区分信号失效与成本主导。
  - 依据：`main.full_ic`、`main.partial_ic`、`bt.excess_2x`、`main.implied_turnover` · 适用范围：后续验证设计 · 边界限制：本论断为研究建议，不构成对当前样本结论的修正。
