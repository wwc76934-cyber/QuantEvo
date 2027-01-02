# 长下影线承接假设与反证检验（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股日内下影线相对实体或振幅的比例是否代表逢低买盘承接？请设计明确的上影线或纯振幅反证以检验其是否仅为短期反转代理。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, (hfq_high - hfq_low) + abs(hfq_close - hfq_open)), 20))`
- **反证表达式**：`neutral(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), (hfq_high - hfq_low) + abs(hfq_close - hfq_open)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.24% |
| `bt.beta` | 0.82600 |
| `bt.excess_0x` | 4.25% |
| `bt.excess_1x` | -0.38% |
| `bt.excess_2x` | -4.80% |
| `bt.ir` | -0.11680 |
| `bt.sharpe` | 0.17410 |
| `bt.turnover` | 15.15270 |
| `challenge.causal_high_vol_ic` | 0.00164 |
| `challenge.causal_low_vol_ic` | 0.00105 |
| `challenge.corr_log_float_mv` | 0.02340 |
| `challenge.corr_low_turn60` | -0.04350 |
| `challenge.corr_mom_230_20` | 0.00910 |
| `challenge.corr_ret5` | 0.02490 |
| `challenge.corr_rolling_beta60` | -0.01690 |
| `challenge.corr_vol10` | -0.03300 |
| `challenge.coverage` | 0.97180 |
| `challenge.daily_rank_autocorr` | 0.94790 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 11.76000 |
| `challenge.mean_ic` | 0.00118 |
| `challenge.nw_t10` | 0.32690 |
| `main.causal_high_vol_ic` | 0.01193 |
| `main.causal_low_vol_ic` | 0.01384 |
| `main.corr_log_float_mv` | 0.04750 |
| `main.corr_low_turn60` | 0.14610 |
| `main.corr_mom_230_20` | 0.06430 |
| `main.corr_ret5` | -0.01980 |
| `main.corr_rolling_beta60` | -0.12630 |
| `main.corr_vol10` | -0.18130 |
| `main.coverage` | 0.97180 |
| `main.daily_rank_autocorr` | 0.94890 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 0.67900 |
| `main.full_ic` | 0.00242 |
| `main.implied_turnover` | 11.44000 |
| `main.mean_ic` | 0.01344 |
| `main.nw_t10` | 3.06730 |
| `main.partial_ic` | 0.01166 |
| `main.partial_t` | 3.03700 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`high`）若下影线相对实体/振幅的比例代表逢低买盘承接，则在 20 日平滑与行业中性化后仍应保留正向预测力，且其信息应显著区别于同口径上影线占比与纯振幅；若平滑后信号消失或与上影线反证同号同强，则原信号仅为短期反转/波动率代理。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：动态中证500成分股，验证期 2020-01-16 至 2022-12-21，20 日平滑+行业中性化口径 · 边界限制：该假设为待检验命题，其成立与否需由后续实证事实与门禁裁决共同判定。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（下影线占比，20 日平滑+行业中性化）在验证期呈现正向平均秩相关，NW t(10) 超过常规显著性阈值，且 2020-2021 与 2022 两个子期方向一致为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：验证期全样本，动态中证500成分股 · 边界限制：仅反映秩相关层面的预测力，不构成因果识别；子期 2022 的 t 值低于全样本水平。
- **[c3]**（置信度：`high`）在加入完整控制变量后，主项残差 IC 虽仍为正，但残差 t 值未达到显著性门槛，说明主项预测力在控制常见风格与波动/反转因子后大幅衰减。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：验证期全样本，完整控制残差回归口径 · 边界限制：部分控制残差仍显著，完整控制残差显著性不足，二者差异提示控制变量集合对结论敏感。
- **[c4]**（置信度：`high`）回测层面，主项在零成本下超额为正，但在 1x 与 2x 交易成本下超额转为负值，且换手率处于较高水平，净收益无法覆盖交易成本。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：验证期回测，76 次调仓，含 purge 间隔 · 边界限制：成本假设为线性比例成本；换手与隐含换手均偏高，成本敏感性结论对成本参数设定有一定依赖。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）对称影线反证（上影线占比，同口径 20 日平滑+行业中性化）的平均秩相关接近零且不显著，与主项未呈现同号同强关系，因此“主项仅为短期反转/波动率代理”的竞争解释未获反证支持；但反证语义裁决为 unknown，尚不足以排除该竞争解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.days`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_low_turn60` · 适用范围：验证期，反证与主项同口径对照 · 边界限制：反证语义裁决为 unknown，且主项与低换手、波动率等变量存在可观相关，竞争解释的排除仍需更直接的反证设计。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为 rejects：完整控制残差显著性、1x/2x 成本下超额为正等关键门禁未通过，因此不能声称全部检验通过，主项信号的经济显著性与稳健性证据不足。
  - 依据：`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.mean_ic` · 适用范围：验证期全部门禁与回测结果 · 边界限制：裁决基于历史 7 项门禁与程序化判定，结论受样本期与成本假设约束。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应以更严格的反证设计（如纯振幅对照、上影线与下影线的联合回归、以及分层波动率/反转控制）检验下影线占比是否提供独立于短期反转与波动率的增量信息，并在更低换手或信号衰减平滑方案下重估成本后超额。
  - 依据：`challenge.mean_ic`、`main.full_ic`、`main.corr_vol10`、`main.corr_ret5`、`bt.turnover` · 适用范围：后续研究设计建议 · 边界限制：建议性论断，未在本轮证据中执行。
