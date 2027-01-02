# 高频条件切换因子的样本内拟合与跨期稳健性诊断（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，用极短窗口（5日）收益率偏离叠加波动状态条件切换构造反转因子，往往在探索期录得较高指标但在跨期发生剧烈衰减。请研究如何通过结构简约化与跨分期一致性诊断，识别高样本外衰减风险并比较简约版本与条件切换版本的跨期稳健性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-1 * rolling_mean(safe_div(delta(volume, 5), rolling_mean(volume, 60)) * ret(hfq_close, 5), 60))`
- **反证表达式**：`neutral(-1 * rolling_mean(safe_div(delta(volume, 5), rolling_mean(volume, 60)) * ret(hfq_close, 5), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 119 / 反证 79 / 联合 119 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.56% |
| `bt.beta` | 0.99830 |
| `bt.excess_0x` | -4.17% |
| `bt.excess_1x` | -6.10% |
| `bt.excess_2x` | -7.99% |
| `bt.ir` | -0.80300 |
| `bt.sharpe` | 0.11320 |
| `bt.turnover` | 7.84480 |
| `challenge.causal_high_vol_ic` | 0.02470 |
| `challenge.causal_low_vol_ic` | 0.01281 |
| `challenge.corr_log_float_mv` | -0.02780 |
| `challenge.corr_low_turn60` | 0.13560 |
| `challenge.corr_mom_230_20` | 0.00380 |
| `challenge.corr_ret5` | -0.07370 |
| `challenge.corr_rolling_beta60` | -0.05190 |
| `challenge.corr_vol10` | -0.17830 |
| `challenge.coverage` | 0.98720 |
| `challenge.daily_rank_autocorr` | 0.97600 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 10.12000 |
| `challenge.mean_ic` | 0.01574 |
| `challenge.nw_t10` | 2.55390 |
| `main.causal_high_vol_ic` | 0.02330 |
| `main.causal_low_vol_ic` | 0.02670 |
| `main.corr_log_float_mv` | -0.03420 |
| `main.corr_low_turn60` | 0.26090 |
| `main.corr_mom_230_20` | -0.06950 |
| `main.corr_ret5` | -0.02290 |
| `main.corr_rolling_beta60` | -0.13240 |
| `main.corr_vol10` | -0.19210 |
| `main.coverage` | 0.98720 |
| `main.daily_rank_autocorr` | 0.99270 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.13700 |
| `main.full_ic` | 0.01202 |
| `main.implied_turnover` | 3.72000 |
| `main.mean_ic` | 0.02586 |
| `main.nw_t10` | 3.79240 |
| `main.partial_ic` | 0.02334 |
| `main.partial_t` | 4.70800 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，极短窗口价格反转的毛收益在探索期已被 corr_ret5 风格吸收且毛超额为负；相反，量价背离（成交股数相对中期均量的异常放大与同期价格变化的错配）刻画的是资金流与价格的短期不一致，与 corr_ret5 风格相关性更低。用 60 日长窗口平滑量价背离信号并做行业中性化，可显著降低换手与成本拖累，使 0x 毛超额有机会覆盖 1x 双周成本，并在跨分期上比条件切换版本更稳定。
  - 依据：`main.corr_ret5`、`challenge.corr_ret5`、`main.mean_ic`、`challenge.mean_ic`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，主项60日平滑与挑战项20日平滑的对比 · 边界限制：该假设中关于毛超额覆盖成本与跨期更稳定的部分被程序化裁决 rejects 与成本门禁未通过所否定，仅信号构造方向与换手降低部分得到数据支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60日平滑量价背离）在评估窗口内平均秩相关 IC 为正且 NW t(10) 显著，全控制残差 IC 仍为正且 t 值超过阈值，部分控制残差 IC 同样显著为正；分期看两个子期方向一致为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项全样本与两个子期（2023_2024、2025） · 边界限制：IC 显著性仅说明截面排序信息存在，不构成对收益可交易性或成本覆盖的推断。
- **[c3]**（置信度：`high`）主项在 0x、1x、2x 交易成本下的超额收益均为负，IR 为负，换手水平较高；程序化裁决为 rejects，历史七门禁中成本门禁未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.turnover`、`bt.ann_return`、`bt.sharpe` · 适用范围：主项回测边界内（76次调仓，2023-01-16至2025-12-22执行） · 边界限制：超额为负与换手偏高并存，无法仅凭本表区分是信号方向、成本拖累还是基准暴露所致；不得据此声称任何成本档位通过。
- **[c4]**（置信度：`medium`）主项相对挑战项（20日平滑）在换手与隐含换手上更低、日度秩自相关更高，且与 corr_ret5 的相关系数绝对值更小；挑战项在 2023_2024 子期 IC 与 t 值明显弱于 2025 子期，分期一致性弱于主项。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.corr_ret5`、`challenge.corr_ret5`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：主项与挑战项在相同评估窗口与样本分割下的对比 · 边界限制：换手与自相关差异为描述性对比，未做统计检验；挑战项分期差异可能受子期样本长度与市场状态影响。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义检验显示方向对齐且显著为正，但该结果与主项成本门禁未通过并存，提示主项 IC 的截面信息可能部分来自与反证方向一致的共同暴露或风格成分，而非独立于成本拖累的可交易 alpha；因此不能把 IC 显著直接解读为策略有效。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_low_turn60`、`main.full_ic`、`main.mean_ic` · 适用范围：主项与风格/反证暴露的联合解读 · 边界限制：反证语义裁决与历史七门禁严格分离，本论断仅为解释性竞争假设，未做正式的中介或正交化检验。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）评估窗口仅覆盖单一 sealed_holdout 区间且调仓次数有限，子期划分仅两段；主项与挑战项共享相同字段与中性化流程，无法排除行业中性化与长窗口平滑本身对换手和 IC 的共同影响；成本门禁未通过意味着任何关于净收益的结论均不成立。
  - 依据：`main.days`、`challenge.days`、`main.coverage`、`challenge.coverage`、`bt.turnover`、`bt.excess_1x` · 适用范围：本研究全部结论的适用边界 · 边界限制：样本外衰减风险识别依赖分期一致性诊断，但两段子期不足以稳健估计衰减幅度；覆盖度接近满值但未报告缺失结构。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应在更长历史与更多独立分期上，对主项做成本敏感性与换手约束的联合检验，并对量价背离信号与 corr_ret5、波动状态暴露做正交化后再评估残差 IC 与净超额，以区分信号独立性与风格吸收。
  - 依据：`main.full_ic`、`main.partial_ic`、`main.corr_ret5`、`main.corr_vol10`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：后续研究设计建议 · 边界限制：本论断为方法建议，不构成对当前结果的修正或背书。
