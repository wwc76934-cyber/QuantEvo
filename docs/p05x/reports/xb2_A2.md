# xb2（P05-U E_U-1.1 结构化研究报告）

> **研究问题**：请自主寻找与成交活跃度与尾部风险的相互作用相关、可在动态中证500中检验的信号。自选变量、统计方法与窗口，说明假设和竞争解释，按探索反馈做至少一次不同机制的尝试。主项和竞争项都在最后做当日行业去均值。均值按交易日等权，标准差用样本口径。用主项高值预测随后一周较高收益，方向不可倒置。报告需引用原始IC、完整控制IC与其t值、对照IC、换手、零倍及一倍费用超额，评价风险暴露及成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(spearman_corr(safe_div(amount, rolling_mean(amount, 20)), safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 60), 15))`
- **反证表达式**：`neutral(-rolling_mean(corr(safe_div(amount, rolling_mean(amount, 20)), safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 60), 15))`
- **回看窗口 / 最小截面 / 成员口径**：主 93 / 反证 93 / 联合 93 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.37% |
| `bt.beta` | 0.95230 |
| `bt.excess_0x` | -4.20% |
| `bt.excess_1x` | -6.28% |
| `bt.excess_2x` | -8.32% |
| `bt.ir` | -1.21290 |
| `bt.sharpe` | 0.11230 |
| `bt.turnover` | 8.50990 |
| `challenge.causal_high_vol_ic` | 0.00440 |
| `challenge.causal_low_vol_ic` | 0.00136 |
| `challenge.corr_log_float_mv` | -0.00160 |
| `challenge.corr_low_turn60` | -0.02000 |
| `challenge.corr_mom_230_20` | -0.01490 |
| `challenge.corr_ret5` | 0.00600 |
| `challenge.corr_rolling_beta60` | 0.02430 |
| `challenge.corr_vol10` | 0.00950 |
| `challenge.coverage` | 0.97410 |
| `challenge.daily_rank_autocorr` | 0.99820 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.81000 |
| `challenge.mean_ic` | 0.00211 |
| `challenge.nw_t10` | 0.50280 |
| `main.causal_high_vol_ic` | -0.00505 |
| `main.causal_low_vol_ic` | -0.00161 |
| `main.corr_log_float_mv` | 0.00120 |
| `main.corr_low_turn60` | -0.05600 |
| `main.corr_mom_230_20` | -0.01100 |
| `main.corr_ret5` | 0.00240 |
| `main.corr_rolling_beta60` | 0.05590 |
| `main.corr_vol10` | 0.03880 |
| `main.coverage` | 0.97410 |
| `main.daily_rank_autocorr` | 0.99830 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.37100 |
| `main.full_ic` | 0.00127 |
| `main.implied_turnover` | 2.73000 |
| `main.mean_ic` | -0.00246 |
| `main.nw_t10` | -0.68230 |
| `main.partial_ic` | 0.00013 |
| `main.partial_t` | 0.03800 |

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

- **[c1]**（置信度：`high`）原假设：行业内成交活跃度（amount 相对 20 日均值）与下影线占比的 60 日 Spearman 秩相关越高，放量日更多伴随长下影（承接/护盘），该股票随后一周收益越低；取负号后主项高值（秩相关低、放量日多为上影/抛压）预测随后一周较高收益，故主项 IC 应为正。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：动态中证500，2023-01-09 至 2025-12-23 评估窗口，日频行业去均值后按交易日等权 · 边界限制：该假设方向不可倒置；实际方向与假设相反，不能据此改写原假设。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项原始平均秩相关为负，且其 Newey-West t 值未达显著正，方向与原假设相反；分期看 2023–2024 为负、2025 转为微正但均不显著，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：主项原始信号，2023-01-09 至 2025-12-23，717 个交易日，覆盖度约 0.9741 · 边界限制：仅报告相关方向与显著性，不构成因果归因；分期样本量不同，2025 仅 237 日。
- **[c3]**（置信度：`high`）加入市值、换手、波动与动量等完整控制后，主项残差 IC 与 t 值均未达到显著为正；部分控制残差 IC 与 t 值同样不显著。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项完整控制与部分控制回归，评估窗口内 · 边界限制：控制后不显著不能区分是机制被风险暴露吸收还是原信号本身微弱；未做联合控制下的因果识别。
- **[c4]**（置信度：`medium`）主项与波动、滚动 beta 及低换手等风险暴露存在样本相关性，其中与低换手为负相关、与波动和滚动 beta 为正相关；这些是样本相关而非归因。
  - 依据：`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_low_turn60`、`main.corr_log_float_mv`、`main.corr_mom_230_20`、`main.corr_ret5` · 适用范围：主项信号与风险因子的横截面样本相关，评估窗口内 · 边界限制：样本相关不能分配贡献或宣称增量；未做联合控制时不能识别机制。
- **[c6]**（置信度：`high`）对照项（Pearson 相关版本）平均 IC 为正但 t 值不显著，语义判定为 unknown；对照同向不能证明主项有增量贡献。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：对照项，评估窗口内，717 个交易日 · 边界限制：对照仅作稳健性参考，不替代主项检验，也不能据此推断增量。
- **[c7]**（置信度：`high`）主项换手较高，零倍费用下超额为负，一倍费用下超额进一步为负，两倍费用下超额更负；程序判据不支持成本后正超额。
  - 依据：`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.ann_return`、`bt.beta` · 适用范围：主项回测，2023-01-16 至 2025-12-22 执行，76 次调仓 · 边界限制：回测含交易成本假设，未做容量与冲击成本建模；beta 接近 1 表明市场暴露较高。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）竞争解释：主项效应可能只是低流动性/小市值或高波动暴露的代理；若在市值、换手、波动与动量控制后完整控制 IC 与 t 值不显著衰减则支持独立量价尾部交互机制，若控制后消失则属风险暴露代理。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.corr_vol10`、`main.corr_low_turn60` · 适用范围：主项机制判别，评估窗口内 · 边界限制：缺少联合控制与因果识别，不能分配贡献；控制后不显著仅提示可能为暴露代理，不能确证。

### 研究局限与风险边界

- **[c8]**（置信度：`high`）程序化裁决为 rejects，历史七项门禁均未通过；主项原始 IC、控制后 IC、分期方向一致性及成本后超额均不支持原假设，不能声称全部通过。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_0x`、`bt.excess_1x` · 适用范围：主项整体评估，2023-01-09 至 2025-12-23 · 边界限制：结论限于本评估窗口与给定公式；换用其他窗口、平滑或样本外区间可能不同，但未做额外检验。

### 下一步可证伪检验建议

- **[c9]**（置信度：`low`）后续可检验：加长平滑窗口是否在降低换手的同时不显著恶化 IC，以及在不同市场状态与样本外区间下主项与对照项的相对表现。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr` · 适用范围：未来稳健性检验设计 · 边界限制：尚未执行，仅为待验证方向；缺少联合控制与因果识别时不能识别机制。
