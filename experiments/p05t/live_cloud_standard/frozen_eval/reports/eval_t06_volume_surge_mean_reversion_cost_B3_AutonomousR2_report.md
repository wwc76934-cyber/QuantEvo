# 单日成交量变化率脉冲引发的换手成本侵蚀归因（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，基于成交股数变化（volume / rolling_mean(volume, 20) 或 delta(volume, 1)）构造的放量反转信号，请重点归因其在双周 0x 毛超额与 1x/2x 实盘成本之间的收益侵蚀结构，并检验中期平滑能否在保留预测方向的同时将换手率控制在可交易区间。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(volume, rolling_mean(volume, 20)), 60))`
- **反证表达式**：`neutral(-rolling_mean(safe_div(volume, rolling_mean(volume, 20)), 120))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 139 / 联合 139 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.95% |
| `bt.beta` | 1.02720 |
| `bt.excess_0x` | -0.65% |
| `bt.excess_1x` | -3.92% |
| `bt.excess_2x` | -7.07% |
| `bt.ir` | -0.59770 |
| `bt.sharpe` | 0.21680 |
| `bt.turnover` | 12.90650 |
| `challenge.causal_high_vol_ic` | 0.02515 |
| `challenge.causal_low_vol_ic` | 0.02524 |
| `challenge.corr_log_float_mv` | -0.01470 |
| `challenge.corr_low_turn60` | 0.17760 |
| `challenge.corr_mom_230_20` | -0.01380 |
| `challenge.corr_ret5` | -0.03160 |
| `challenge.corr_rolling_beta60` | -0.06380 |
| `challenge.corr_vol10` | -0.27420 |
| `challenge.coverage` | 0.98530 |
| `challenge.daily_rank_autocorr` | 0.99100 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 6.03000 |
| `challenge.mean_ic` | 0.02522 |
| `challenge.nw_t10` | 3.92170 |
| `main.causal_high_vol_ic` | 0.02485 |
| `main.causal_low_vol_ic` | 0.02175 |
| `main.corr_log_float_mv` | -0.01150 |
| `main.corr_low_turn60` | 0.08370 |
| `main.corr_mom_230_20` | 0.02460 |
| `main.corr_ret5` | -0.04930 |
| `main.corr_rolling_beta60` | -0.00440 |
| `main.corr_vol10` | -0.25200 |
| `main.coverage` | 0.98530 |
| `main.daily_rank_autocorr` | 0.98770 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.43900 |
| `main.full_ic` | 0.00692 |
| `main.implied_turnover` | 8.06000 |
| `main.mean_ic` | 0.02252 |
| `main.nw_t10` | 3.98740 |
| `main.partial_ic` | 0.02075 |
| `main.partial_t` | 4.05200 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）放量反转信号的信息衰减慢于日频噪声，延长平滑窗口可降低信号日度抖动与双周换手，在保留全控制残差 IC 方向的同时把换手压入可交易区间，使 0x 毛超额覆盖 1x 成本。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x` · 适用范围：动态中证500成分股，双周调仓，2023-01-09至2025-12-23样本外窗口 · 边界限制：该假设中“0x 毛超额覆盖 1x 成本”部分与签名统计表方向相反，需在后续检验中重新表述为条件性目标而非已证结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正且统计显著，NW t 值高于常用阈值，分期方向一致为正；但完整控制残差 IC 的 t 值未达到显著阈值，部分控制残差 IC 则保持显著为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项表达式 neutral(-rolling_mean(safe_div(volume, rolling_mean(volume, 20)), 60))，双周调仓 · 边界限制：完整控制残差 IC 未通过门禁，说明主项预测力在加入全部控制变量后大幅削弱，不能据此断言信号独立于控制变量。
- **[c3]**（置信度：`high`）回测层面，主项在 0x、1x、2x 交易成本下的超额均为负，且随成本倍数上升而进一步恶化；换手率处于高位，隐含换手亦高于挑战项。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：双周调仓回测，2023-01-09至2025-12-23 · 边界限制：0x 毛超额已为负，收益侵蚀不能仅归因于交易成本，信号方向在组合层面未转化为正超额。
- **[c4]**（置信度：`high`）挑战项（更长平滑窗口）的平均秩相关与 NW t 值均高于主项，日度秩自相关更高，隐含换手更低，且与低换手因子的相关性更强。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.daily_rank_autocorr`、`challenge.implied_turnover`、`challenge.corr_low_turn60`、`main.daily_rank_autocorr`、`main.implied_turnover` · 适用范围：挑战项表达式 neutral(-rolling_mean(safe_div(volume, rolling_mean(volume, 20)), 120)) · 边界限制：挑战项换手下降但回测超额仍为负，平滑降低换手并未自动带来正超额，且挑战项与低换手因子相关性上升提示风格暴露变化。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义检验显示挑战项方向与预期一致且显著为正，但该结果仅作为稳健性/竞争性对照，不能替代主项在完整控制残差与成本后超额上的门禁失败；主项预测力可能部分来自与低换手、波动等控制变量的共同暴露，而非独立的放量反转机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`main.corr_vol10`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：反证语义与主项控制变量相关性对照 · 边界限制：相关性为横截面秩相关，不能直接识别因果来源；反证语义与历史七门禁严格分离，不可混用。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为 rejects：完整控制残差 IC 门禁与 1x/2x 成本超额门禁均未通过，因此不能声称信号全部通过检验；0x 毛超额为负意味着收益侵蚀结构不能简单归因于成本倍数。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`main.full_ctrl_t10` · 适用范围：E_T-1.0 程序化裁决 · 边界限制：门禁失败仅针对当前表达式与样本窗口，不排除其他平滑窗口或中性化方式下表现不同。

### 证据不足 / 明确标记未知项

- **[c8]**（置信度：`low`）放量反转信号的信息衰减速度是否确实慢于日频噪声，以及中期平滑在保留预测方向的同时能否将换手压入可交易区间，在当前证据下尚不能确认。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.mean_ic`、`challenge.mean_ic` · 适用范围：信号衰减与平滑-换手权衡 · 边界限制：日度秩自相关仅反映排序稳定性，不能直接度量信息衰减速度；换手可交易区间阈值未在证据中给出。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）需在保持全控制残差 IC 方向的前提下，系统扫描平滑窗口与中性化方式，检验换手能否压入可交易区间并使 0x 毛超额转正，再评估 1x/2x 成本覆盖。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`bt.turnover`、`main.full_ic`、`bt.excess_0x` · 适用范围：后续研究设计 · 边界限制：当前样本外窗口内 0x 毛超额为负，窗口扫描存在过拟合风险，需保留独立验证期。
