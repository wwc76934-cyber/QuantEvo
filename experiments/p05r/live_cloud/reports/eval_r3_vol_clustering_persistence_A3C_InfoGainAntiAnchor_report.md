# 收盘收益率波动率期限斜率与聚集持续性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股短期收盘收益率波动率与中长期波动率之比所刻画的波动聚集/风险状态斜率，是否比静态波动水平更能稳健预测未来五日收益？请重点检验其相对传统 10 日波动率与换手的增量残差，并在控制双周换手成本的前提下分析不同市场波动环境下的表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`FORMULA_MISMATCH` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(delta(log(rolling_std(ret(hfq_close, 1), 5)), 20), 60), rolling_std(ret(hfq_close, 1), 20)))`
- **反证表达式**：`rank(negative(spearman_corr(rolling_std(ret(hfq_close, 1), 5), turn, 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 85 / 反证 25 / 联合 85 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.01% |
| `bt.beta` | 0.86540 |
| `bt.excess_0x` | 2.43% |
| `bt.excess_1x` | -1.12% |
| `bt.excess_2x` | -4.54% |
| `bt.ir` | -0.11070 |
| `bt.sharpe` | 0.37830 |
| `bt.turnover` | 13.62370 |
| `challenge.causal_high_vol_ic` | 0.01358 |
| `challenge.causal_low_vol_ic` | 0.01113 |
| `challenge.corr_log_float_mv` | -0.02820 |
| `challenge.corr_low_turn60` | 0.06300 |
| `challenge.corr_mom_230_20` | -0.02190 |
| `challenge.corr_ret5` | -0.01650 |
| `challenge.corr_rolling_beta60` | -0.05920 |
| `challenge.corr_vol10` | -0.12680 |
| `challenge.coverage` | 0.99160 |
| `challenge.daily_rank_autocorr` | 0.82210 |
| `challenge.days` | 715.00000 |
| `challenge.implied_turnover` | 20.58000 |
| `challenge.mean_ic` | 0.01173 |
| `challenge.nw_t10` | 2.47090 |
| `main.causal_high_vol_ic` | -0.03300 |
| `main.causal_low_vol_ic` | -0.02066 |
| `main.corr_log_float_mv` | 0.04290 |
| `main.corr_low_turn60` | -0.07530 |
| `main.corr_mom_230_20` | 0.02700 |
| `main.corr_ret5` | 0.01090 |
| `main.corr_rolling_beta60` | 0.07000 |
| `main.corr_vol10` | 0.32030 |
| `main.coverage` | 0.99160 |
| `main.daily_rank_autocorr` | 0.98810 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.24500 |
| `main.full_ic` | 0.00114 |
| `main.implied_turnover` | 9.41000 |
| `main.mean_ic` | -0.02370 |
| `main.nw_t10` | -2.47200 |
| `main.partial_ic` | -0.01121 |
| `main.partial_t` | -2.41300 |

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

- **[c1]**（置信度：`low`）短期波动相对中期趋势的偏离（波动聚集斜率）在剔除静态 10 日波动率与换手水平后，仍能正向预测未来 5 日收益；平滑窗口可显著降低换手，使双周费后收益转正。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23密封留出样本，主项公式（85日回看） · 边界限制：该假设在本次评估中被程序化门禁整体否决（verdict=rejects），仅作为待检验命题保留，不能视为已获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且统计显著（NW t(10) 为负、绝对值超过 2），与假设的正向预测方向相反；分期看 2023-2024 与 2025 两个子区间方向均为负，且 2023-2024 子区间显著、2025 子区间不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与分期子样本 · 边界限制：仅反映秩相关方向与显著性，不构成对任何生成机制的因果认定；2025 子区间样本天数较少、显著性弱。
- **[c3]**（置信度：`high`）在控制静态 10 日波动率与换手后，主项残差 IC 仍为负：部分控制残差 IC 为负且 t 值绝对值超过 2，完整控制残差 IC 接近零且 t 值远低于 2，说明增量预测能力未达正向显著门槛。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_vol10` · 适用范围：主项相对传统 10 日波动率与换手水平的增量残差检验 · 边界限制：残差 IC 符号为负，与假设方向相反；完整控制后接近零，不能据此推断存在被静态波动率完全吸收的正向增量。
- **[c4]**（置信度：`high`）成本后表现不支持假设：零成本超额为正，但在 1x 与 2x 交易成本下超额均为负；主项换手水平较高，隐含换手亦处于高位，换手负担明显侵蚀费后收益。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：双周调仓回测（76 次再平衡），1x/2x 成本情景 · 边界限制：成本情景为参数化假设，未覆盖冲击成本的非线性；零成本超额为正不代表可交易收益。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（换手与短期波动的秩相关取负）在增量语义下观测到正向平均 IC 且 NW t(10) 超过 2，但其语义裁决为 unknown，且与主项方向相反；同时主项与 10 日波动率呈正相关、与低换手代理呈负相关（指向更高原始换手），提示主项信号可能主要承载静态波动/换手暴露而非独立的波动聚集斜率信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`challenge.corr_vol10`、`main.corr_vol10`、`main.corr_low_turn60`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：反证项与主项的相关结构及高/低波动环境因果切片 · 边界限制：反证语义裁决为 unknown，不能作为独立稳健性证据；相关结构仅提示竞争性解释，不构成因果归因；主项在高/低波动环境下的因果切片 IC 均为负，与反证项方向不一致。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）本次评估存在公式不匹配（oracle verdict=FORMULA_MISMATCH），反证项双引擎最大差异非零，且历史七项门禁中主项 IC、显著性、分期一致性、部分/完整控制残差与成本后超额均未通过，程序化裁决为 rejects；因此不能声称假设获得验证，也不能声称全部门禁通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：评估协议与门禁裁决层面 · 边界限制：公式不匹配可能影响主项与反证项的可比性；历史第 7 项仅作对照参考，不替代反证语义裁决。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应在修正公式不匹配后，重新检验波动聚集斜率在剔除静态波动率与换手后的增量残差，并在更细的市场波动分层与不同平滑窗口下评估换手与费后收益的权衡。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.turnover`、`main.implied_turnover`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：后续研究设计 · 边界限制：需先解决公式一致性问题，否则增量检验结论不可比；分层样本量可能不足以保证统计功效。
