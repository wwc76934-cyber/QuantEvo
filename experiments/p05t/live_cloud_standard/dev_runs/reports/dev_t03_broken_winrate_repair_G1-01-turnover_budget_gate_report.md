# 修复正收益天数占比的错误公式实现（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，历史实验误用 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20` 衡量正收益天数占比（实际计算的是截断涨幅均值而非 I(ret>0) 胜率）。请修复为严格的正收益天数占比指标，并检验其在控制风格与交易成本后的独立价值。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 60), 60), 20))`
- **反证表达式**：`neutral(rolling_mean(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 60), 60), 20) - rolling_mean(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 60), 60), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 120 / 联合 120 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.24% |
| `bt.beta` | 1.00600 |
| `bt.excess_0x` | 4.69% |
| `bt.excess_1x` | 2.52% |
| `bt.excess_2x` | 0.40% |
| `bt.ir` | 0.36990 |
| `bt.sharpe` | 0.27690 |
| `bt.turnover` | 7.03110 |
| `challenge.causal_high_vol_ic` | -0.00193 |
| `challenge.causal_low_vol_ic` | -0.01670 |
| `challenge.corr_log_float_mv` | 0.00540 |
| `challenge.corr_low_turn60` | -0.00930 |
| `challenge.corr_mom_230_20` | -0.03170 |
| `challenge.corr_ret5` | 0.01460 |
| `challenge.corr_rolling_beta60` | -0.00960 |
| `challenge.corr_vol10` | 0.06980 |
| `challenge.coverage` | 0.99960 |
| `challenge.daily_rank_autocorr` | 0.99750 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 4.36000 |
| `challenge.mean_ic` | -0.01363 |
| `challenge.nw_t10` | -2.91190 |
| `main.causal_high_vol_ic` | -0.00961 |
| `main.causal_low_vol_ic` | -0.00992 |
| `main.corr_log_float_mv` | 0.18810 |
| `main.corr_low_turn60` | -0.12690 |
| `main.corr_mom_230_20` | 0.29170 |
| `main.corr_ret5` | 0.01140 |
| `main.corr_rolling_beta60` | 0.06770 |
| `main.corr_vol10` | 0.16880 |
| `main.coverage` | 0.99960 |
| `main.daily_rank_autocorr` | 0.99880 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -0.12900 |
| `main.full_ic` | -0.00075 |
| `main.implied_turnover` | 1.91000 |
| `main.mean_ic` | -0.00986 |
| `main.nw_t10` | -1.23370 |
| `main.partial_ic` | -0.00621 |
| `main.partial_t` | -1.05400 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）将指标修复为严格的正收益天数占比（60日窗口内 I(ret>0) 的均值，再经20日平滑与行业中性化）后，该指标应比原截断涨幅均值更接近稳定的胜率/路径质量度量，且日度抖动被平滑压制后换手下降，并在控制风格后仍保留对未来5日收益的独立解释力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.implied_turnover`、`main.corr_ret5` · 适用范围：动态中证500成分股，验证期2020-01-16至2022-12-21 · 边界限制：该假设的独立信息部分未获数据支持，主项与残差IC均为负且不显著。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（行业中性化后的严格正收益天数占比平滑值）在验证期平均秩相关为负且不显著，NW t(10) 未达正向门槛，两个子期方向均为负；部分控制与完整控制残差IC同样为负且不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本与子期（2020_2021、2022） · 边界限制：仅反映该样本窗口与当前universe下的统计表现，不能外推为指标在所有市场状态下无效。
- **[c3]**（置信度：`high`）回测层面，主项在0x、1x、2x交易成本下的超额收益均为正，但随成本上升逐级收窄；换手水平较高，隐含换手与回测换手均处于较高量级，且日度秩自相关很高、覆盖率接近满值。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`main.daily_rank_autocorr`、`main.coverage` · 适用范围：验证期回测边界内（76次调仓，purge_gap已遵守） · 边界限制：正超额与统计显著性IC不一致，成本后超额接近盈亏平衡，不能据此认定因子有效。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证对照（60日窗口占比减去其60日均值的差分形式）在稳健性语义下方向与预期相反且显著为负，说明该指标族的信息更可能来自水平/路径质量而非短期变化，且主项与波动、动量类风格存在可观相关性，独立信息可能被风格暴露吸收。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.corr_low_turn60` · 适用范围：反证语义与风格相关性诊断 · 边界限制：反证语义与历史7门禁参考严格分离，不能替代主项显著性判断；相关性为秩相关，未构成因果归因。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为拒绝：主项IC、NW t、分期方向一致性、部分/完整控制残差均未通过正向门槛，仅成本超额一项通过；因此不能声称该修复指标具备统计显著的独立预测价值。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0 门禁裁决范围 · 边界限制：结论受样本窗口、universe（动态中证500）与当前中性化/平滑设定约束。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更长样本与不同窗口/平滑参数下检验严格胜率指标的稳定性，并检验其与波动、动量、规模风格的增量解释是否在更严格正交化后仍成立。
  - 依据：`main.corr_vol10`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.partial_ic`、`main.full_ic` · 适用范围：研究设计建议 · 边界限制：仅为待检验方向，未提供新的实证证据。
