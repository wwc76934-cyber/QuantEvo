# 换手率时序分位（ts_rank(turn)）相对静态低换手风格的剥离检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当日换手率在其过去中期窗口内的时序百分位（ts_rank(turn, N)），在控制静态低换手因子（low_turn60）与市值后，是否仍具独立于静态流动性风格的预测能力？若被风格完全吸收请诚实判定为伪 Alpha。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(ts_rank(turn, 60))`
- **反证表达式**：`rank(rolling_mean(turn, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.63% |
| `bt.beta` | 0.94960 |
| `bt.excess_0x` | -1.58% |
| `bt.excess_1x` | -6.96% |
| `bt.excess_2x` | -12.04% |
| `bt.ir` | -0.78600 |
| `bt.sharpe` | 0.07350 |
| `bt.turnover` | 21.59880 |
| `challenge.causal_high_vol_ic` | 0.02280 |
| `challenge.causal_low_vol_ic` | -0.06633 |
| `challenge.corr_log_float_mv` | -0.07820 |
| `challenge.corr_low_turn60` | -1.00000 |
| `challenge.corr_mom_230_20` | 0.09380 |
| `challenge.corr_ret5` | -0.03290 |
| `challenge.corr_rolling_beta60` | 0.52220 |
| `challenge.corr_vol10` | 0.48700 |
| `challenge.coverage` | 0.99370 |
| `challenge.daily_rank_autocorr` | 0.99970 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 0.34000 |
| `challenge.mean_ic` | -0.04432 |
| `challenge.nw_t10` | -2.48540 |
| `main.causal_high_vol_ic` | -0.05973 |
| `main.causal_low_vol_ic` | -0.01333 |
| `main.corr_log_float_mv` | 0.01590 |
| `main.corr_low_turn60` | 0.06600 |
| `main.corr_mom_230_20` | -0.05350 |
| `main.corr_ret5` | 0.27360 |
| `main.corr_rolling_beta60` | -0.02240 |
| `main.corr_vol10` | 0.21860 |
| `main.coverage` | 0.99370 |
| `main.daily_rank_autocorr` | 0.60550 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.59500 |
| `main.full_ic` | -0.00623 |
| `main.implied_turnover` | 19.48000 |
| `main.mean_ic` | -0.02479 |
| `main.nw_t10` | -3.02680 |
| `main.partial_ic` | -0.01826 |
| `main.partial_t` | -3.76700 |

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

- **[c1]**（置信度：`high`）在动态中证500成分股中，ts_rank(turn, 60) 若在控制静态低换手因子与市值后仍具正向预测力，则存在独立于静态流动性风格的短期交易活跃度Alpha；否则应判定为伪Alpha。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设的检验依赖静态低换手因子与市值的控制设定，未覆盖其他流动性代理变量。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项 ts_rank(turn, 60) 的平均秩相关为负，且其 NW t 统计量显著为负，未达到正向预测门槛。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：主项全样本评估窗口 · 边界限制：仅反映秩相关方向与显著性，不单独构成因果解释。
- **[c3]**（置信度：`high`）在完整控制静态低换手因子与市值后，主项残差 IC 为负且其 t 统计量未达到正向显著门槛；部分控制残差 IC 亦为负。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项控制回归残差检验 · 边界限制：控制变量集合限于 low_turn60 与市值，未穷尽全部风格因子。
- **[c4]**（置信度：`high`）回测在零成本、1x 与 2x 交易成本下的超额收益均为负，换手率处于较高水平，且 IR 为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir` · 适用范围：主项策略回测区间 · 边界限制：回测结果受再平衡频率与成本假设影响，不能外推至其他执行设定。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（静态低换手因子）的平均 IC 与 NW t 统计量均为负，且与主项的相关性很低；反证语义判定为 unknown，说明静态低换手风格并未以正向方式解释主项，主项的负向表现更可能来自其自身方向设定而非被静态流动性风格吸收。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`main.corr_low_turn60` · 适用范围：主项与静态低换手因子的对照检验 · 边界限制：反证语义为 unknown，不能据此确认唯一竞争机制；相关性为低量级，需结合其他风格因子进一步排查。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为 rejects，历史七项门禁均未通过，因此不能声称该信号通过任何正向检验；主项与反证项在子区间上的方向与显著性存在差异，结论对样本期划分敏感。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.days`、`challenge.days` · 适用范围：整体评估与子区间稳健性 · 边界限制：子区间差异提示需更长样本或滚动窗口验证，当前结论仅适用于给定评估窗口。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更细粒度流动性代理（如成交额、买卖价差代理）与行业中性化框架下重新检验 ts_rank(turn, N) 的增量信息，并测试不同回看窗口与方向反转设定。
  - 依据：`main.partial_ic`、`main.full_ic`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：后续研究设计 · 边界限制：属于研究建议，尚未执行，不构成当前证据。
