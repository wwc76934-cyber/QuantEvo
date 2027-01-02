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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，个股当日换手率在过去中期窗口内的时序百分位（ts_rank(turn, N)）刻画短期流动性/交易活跃度的相对抬升；若该信号在控制静态低换手因子（rolling_mean(turn,60)）与市值后仍具正向预测力，则说明存在独立于静态流动性风格的短期交易活跃度Alpha；若被静态低换手与市值完全吸收，则判定为伪Alpha。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，样本外评估窗口 · 边界限制：该假设为研究起点，需由后续实证事实检验；假设本身不构成结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在样本外评估窗口内的平均秩相关为负，且 Newey-West t 统计量显著为负；分期看，两个子区间的主项平均秩相关均为负，方向一致为负而非正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项 ts_rank(turn, 60) 在全样本外窗口及两个子区间 · 边界限制：仅反映秩相关方向与显著性，不直接等同于可交易收益；样本外窗口长度有限。
- **[c3]**（置信度：`high`）在部分控制与完整控制（静态低换手因子与市值）后，主项残差 IC 仍为负，完整控制残差 t 统计量未达到正向显著门槛；主项与静态低换手因子的截面相关性较弱。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_low_turn60`、`main.corr_log_float_mv` · 适用范围：主项在控制静态低换手与市值后的残差表现 · 边界限制：残差 IC 为负且不显著，不能据此推断存在独立正向 Alpha；控制变量集合有限。
- **[c4]**（置信度：`high`）回测层面，主项在零成本、1x 与 2x 交易成本下的超额收益均为负，信息比率与夏普比率为负或偏低，换手率处于较高水平；程序化门禁裁决为 rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`bt.ann_return`、`bt.beta` · 适用范围：样本外回测窗口，含成本敏感性 · 边界限制：回测结果受再平衡频率与成本假设影响；不能外推至其他市场或样本期。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义检验（增量检验）观测到的平均 IC 与 t 统计量均为负，语义裁决为 unknown；结合主项与静态低换手因子相关性较弱但残差 IC 仍为负的事实，竞争性解释是：该时序百分位信号可能主要捕捉短期反转或波动/贝塔暴露的负向效应，而非独立于静态流动性风格的正向交易活跃度 Alpha。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.corr_low_turn60` · 适用范围：反证语义与主项相关性结构 · 边界限制：反证语义裁决为 unknown，竞争性解释尚未被独立实验确证；相关性结构仅提供间接线索。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）本评估受限于单一市场（动态中证500成分股）、有限样本外窗口与固定回看窗口；主项日度秩自相关中等，换手率隐含水平较高，且控制变量仅覆盖静态低换手与市值，未穷尽其他风格暴露，因此结论的普适性有限。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`main.days`、`main.coverage`、`main.corr_mom_230_20`、`main.corr_log_float_mv` · 适用范围：评估设计与样本范围 · 边界限制：未做多窗口、多市场与更全面风格控制的稳健性检验。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与多市场、多回看窗口下，加入短期反转、波动率与贝塔等风格控制，并采用正交化与分层组合检验，以区分该信号是负向短期反转暴露还是独立流动性效应。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.full_ic`、`main.partial_ic` · 适用范围：后续研究设计建议 · 边界限制：仅为检验方向建议，不构成对当前结论的修正。
