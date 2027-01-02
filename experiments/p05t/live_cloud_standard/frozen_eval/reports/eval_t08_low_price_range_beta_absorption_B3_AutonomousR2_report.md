# 距中期最低收盘价涨幅（反弹幅度）的风格暴露与伪 Alpha 识别（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，当前收盘价相对过去中期（60至120日）最低收盘价的累计反弹幅度（close / rolling_min(close, N) - 1），请严格检验其在剥离传统动量、短期反转与波动率暴露后是真实独立 Alpha 还是已知风格组合的伪 Alpha，须给出风格吸收证据。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(hfq_close / rolling_min(hfq_close, 60) - 1, rolling_std(ret(hfq_close, 1), 60)))`
- **反证表达式**：`neutral(hfq_close / rolling_min(hfq_close, 60) - 1)`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 60 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.90% |
| `bt.beta` | 0.93460 |
| `bt.excess_0x` | -4.15% |
| `bt.excess_1x` | -6.71% |
| `bt.excess_2x` | -9.19% |
| `bt.ir` | -0.67140 |
| `bt.sharpe` | 0.08510 |
| `bt.turnover` | 10.41810 |
| `challenge.causal_high_vol_ic` | -0.04833 |
| `challenge.causal_low_vol_ic` | -0.01793 |
| `challenge.corr_log_float_mv` | 0.18180 |
| `challenge.corr_low_turn60` | -0.13680 |
| `challenge.corr_mom_230_20` | 0.14420 |
| `challenge.corr_ret5` | 0.26720 |
| `challenge.corr_rolling_beta60` | 0.05990 |
| `challenge.corr_vol10` | 0.27670 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.96410 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 7.18000 |
| `challenge.mean_ic` | -0.02544 |
| `challenge.nw_t10` | -2.84890 |
| `main.causal_high_vol_ic` | -0.04602 |
| `main.causal_low_vol_ic` | 0.00351 |
| `main.corr_log_float_mv` | 0.19770 |
| `main.corr_low_turn60` | -0.02710 |
| `main.corr_mom_230_20` | 0.13790 |
| `main.corr_ret5` | 0.31690 |
| `main.corr_rolling_beta60` | -0.02320 |
| `main.corr_vol10` | 0.17210 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.95890 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.41300 |
| `main.full_ic` | 0.00288 |
| `main.implied_turnover` | 8.04000 |
| `main.mean_ic` | -0.00871 |
| `main.nw_t10` | -0.87870 |
| `main.partial_ic` | -0.01092 |
| `main.partial_t` | -1.36400 |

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

- **[c1]**（置信度：`medium`）按同期日收益波动率归一化后的波动率调整反弹因子，在行业内仍可能保留独立的超跌修复信息，且方向为负（反弹越大、未来5日收益越低）；若该假设成立，则未归一化反弹的负IC应部分来自波动率暴露而非独立Alpha。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic`、`challenge.corr_vol10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本窗口，5日预测期 · 边界限制：该假设为待检验命题，本报告仅提供程序化统计证据，不构成对机制成立的确认。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（波动率归一化反弹）在全样本上平均秩相关为负且绝对值很小，Newey-West t(10)未达到显著阈值；分期看，2023-2024子期方向为正但不显著，2025子期方向为负且显著，两期方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项因子，全样本与分期 · 边界限制：分期方向不一致，不能据此推断稳定的方向性Alpha。
- **[c3]**（置信度：`high`）在剥离传统动量、短期反转与波动率等风格暴露后，主项的部分控制残差IC为负且t值不显著，完整控制残差IC接近零且t值不显著；程序化门禁裁决为rejects，历史七项门禁均未通过。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项因子，风格吸收检验 · 边界限制：残差IC不显著仅说明在当前控制集下未检出独立增量，不等于证明不存在任何独立信息。
- **[c4]**（置信度：`high`）主项回测在0x、1x、2x交易成本下的超额收益均为负，换手率处于较高水平，且隐含换手与实测换手均偏高；组合beta接近1。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.beta`、`bt.ir`、`bt.sharpe` · 适用范围：主项因子回测，2023-01-16至2025-12-22执行窗口 · 边界限制：回测结果受换手与成本假设影响，且样本窗口有限。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）未归一化的原始反弹因子与短期反转、波动率暴露存在明显相关，其负IC在高波动分组中更强；一种竞争性解释是原始反弹的负向预测主要反映已知风格组合（短期反转与波动率）的复合暴露，而非独立的超跌修复Alpha。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.corr_ret5`、`main.corr_vol10`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：原始反弹因子与归一化因子的风格相关结构对比 · 边界限制：相关结构仅提供风格暴露证据，不能单独证明因果机制；反证语义裁决为unknown，方向与预期不一致。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）本检验的样本窗口有限且分期方向不一致，风格控制集仅覆盖动量、短期反转、波动率、规模、换手与beta等有限维度，无法排除未纳入控制的其他风格或非线性暴露；此外反证语义裁决为unknown，不能作为独立增量Alpha的正面证据。
  - 依据：`main.days`、`challenge.days`、`main.corr_log_float_mv`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_rolling_beta60`、`challenge.corr_log_float_mv`、`challenge.corr_low_turn60`、`challenge.corr_mom_230_20`、`challenge.corr_rolling_beta60` · 适用范围：全样本与风格控制维度 · 边界限制：结论受控制集完备性与样本长度约束。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长样本与更多风格控制（如行业中性化细化、流动性分层、非线性波动率暴露）下重复检验归一化反弹的残差IC，并检验其在高波动与低波动分组中的方向一致性，以区分独立超跌修复信息与波动率伪影。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：后续研究设计 · 边界限制：该论断为研究建议，不构成当前证据结论。
