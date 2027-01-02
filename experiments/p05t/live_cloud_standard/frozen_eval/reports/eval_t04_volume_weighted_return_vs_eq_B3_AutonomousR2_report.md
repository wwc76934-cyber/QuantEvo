# 成交金额加权收益率与等权收益率差值的增量反证（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期内以成交金额加权的平均日收盘收益率减去同期等权平均日收盘收益率（衡量资金集中成交日是否集中在上涨日或下跌日），是否相对单纯等权累计收益率具有可检验的增量预测价值？请以等权收益率为反证并评估成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-(rolling_sum(safe_div(amount, rolling_sum(amount, 60)) * ret(hfq_close, 1), 60) - rolling_mean(ret(hfq_close, 1), 60)))`
- **反证表达式**：`rank(ret(hfq_close, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 119 / 反证 61 / 联合 119 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.44% |
| `bt.beta` | 0.98140 |
| `bt.excess_0x` | -0.37% |
| `bt.excess_1x` | -2.55% |
| `bt.excess_2x` | -4.69% |
| `bt.ir` | -0.36880 |
| `bt.sharpe` | 0.29240 |
| `bt.turnover` | 8.54730 |
| `challenge.causal_high_vol_ic` | -0.05907 |
| `challenge.causal_low_vol_ic` | -0.00740 |
| `challenge.corr_log_float_mv` | 0.27610 |
| `challenge.corr_low_turn60` | -0.09490 |
| `challenge.corr_mom_230_20` | 0.29890 |
| `challenge.corr_ret5` | 0.23720 |
| `challenge.corr_rolling_beta60` | -0.01690 |
| `challenge.corr_vol10` | 0.19680 |
| `challenge.coverage` | 0.98720 |
| `challenge.daily_rank_autocorr` | 0.97510 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.44000 |
| `challenge.mean_ic` | -0.02015 |
| `challenge.nw_t10` | -1.30370 |
| `main.causal_high_vol_ic` | 0.02764 |
| `main.causal_low_vol_ic` | 0.03333 |
| `main.corr_log_float_mv` | -0.04900 |
| `main.corr_low_turn60` | 0.27060 |
| `main.corr_mom_230_20` | -0.04420 |
| `main.corr_ret5` | -0.04870 |
| `main.corr_rolling_beta60` | -0.16470 |
| `main.corr_vol10` | -0.25560 |
| `main.coverage` | 0.98720 |
| `main.daily_rank_autocorr` | 0.97940 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 3.21300 |
| `main.full_ic` | 0.01553 |
| `main.implied_turnover` | 4.53000 |
| `main.mean_ic` | 0.03192 |
| `main.nw_t10` | 5.07990 |
| `main.partial_ic` | 0.02899 |
| `main.partial_t` | 5.82600 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，成交金额高度集中于下跌日（金额加权平均日收益低于等权平均日收益）所构成的负向集中度在中期内具有反转含义，取负号并经行业中性化与60日平滑后的金额加权-等权收益差应对未来5个交易日收益产生正向预测力，且相对单纯等权累计收益率具有增量信息。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，5日预测期 · 边界限制：该假设的方向性在反证对照中未获确认，且成本后超额为负，假设整体未被程序化门禁接受。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在评估窗口内的平均秩相关为正且统计显著，NW t(10) 亦为正且显著；分期看2023-2024与2025两个子区间方向一致为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号，全样本评估窗口 · 边界限制：仅描述主项自身的预测统计量，不构成对增量信息或成本可行性的结论。
- **[c3]**（置信度：`high`）在加入部分控制与完整控制后，主项残差秩相关仍为正且 t 值显著，说明主项预测力在控制变量集合下未被完全吸收。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，部分控制与完整控制残差检验 · 边界限制：残差显著仅说明与所纳入控制变量不完全共线，不等同于对等权累计收益率反证的增量确认。
- **[c4]**（置信度：`high`）回测层面主项在零成本、1倍与2倍交易成本下的超额收益均为负，信息比率与夏普比率未显示成本后优势，且换手水平较高。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`bt.ann_return`、`bt.beta` · 适用范围：主项信号回测，76次再平衡，2023-01至2025-12 · 边界限制：成本后超额为负，程序化门禁裁决为 rejects，不能声称全部门禁通过。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）作为反证的单纯等权累计收益率信号在评估窗口内平均秩相关为负且不显著，其方向与主项假设预期的正向增量关系不一致；反证语义裁决为 unknown，因此无法据此确认主项相对等权累计收益率具有可检验的增量预测价值。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.days` · 适用范围：反证对照信号，评估窗口 · 边界限制：反证语义为 unknown 而非明确否定，不能据此断言增量信息不存在，只能说明当前证据不足以支持增量结论。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项信号与低换手、波动率等控制变量存在一定相关性，且日度秩自相关较高，信号可能部分反映既有风格或低换手暴露，而非独立的资金集中度反转机制。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.daily_rank_autocorr` · 适用范围：主项信号与挑战控制变量的相关性诊断 · 边界限制：相关性诊断不能单独确定因果归属，需结合残差检验与成本结果综合判断。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更严格的反证设计下检验主项相对等权累计收益率的增量信息，并针对高换手特征评估换手约束或信号平滑参数对成本后超额的影响。
  - 依据：`challenge.mean_ic`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：后续研究设计建议 · 边界限制：属于待检验方向，当前证据不支持直接采纳该信号。
