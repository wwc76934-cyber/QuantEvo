# yc1（P05-U E_U-1.1 结构化研究报告）

> **研究问题**：动态中证500可交易样本中，考察最近21日换手率样本标准差，对照为同窗换手率均值。主项和竞争项都在最后做当日行业去均值。均值按交易日等权，标准差用样本口径。用主项高值预测随后一周较高收益，方向不可倒置。报告需引用原始IC、完整控制IC与其t值、对照IC、换手、零倍及一倍费用超额，评价风险暴露及成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_std(turn,21))`
- **反证表达式**：`neutral(rolling_mean(turn,21))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -8.76% |
| `bt.beta` | 1.12750 |
| `bt.excess_0x` | -9.44% |
| `bt.excess_1x` | -11.95% |
| `bt.excess_2x` | -14.40% |
| `bt.ir` | -1.16010 |
| `bt.sharpe` | -0.34090 |
| `bt.turnover` | 9.44010 |
| `challenge.causal_high_vol_ic` | -0.02793 |
| `challenge.causal_low_vol_ic` | -0.03815 |
| `challenge.corr_log_float_mv` | -0.10560 |
| `challenge.corr_low_turn60` | -0.68290 |
| `challenge.corr_mom_230_20` | 0.12410 |
| `challenge.corr_ret5` | -0.00900 |
| `challenge.corr_rolling_beta60` | 0.25190 |
| `challenge.corr_vol10` | 0.37130 |
| `challenge.coverage` | 0.99380 |
| `challenge.daily_rank_autocorr` | 0.99790 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 1.83000 |
| `challenge.mean_ic` | -0.03602 |
| `challenge.nw_t10` | -5.58860 |
| `main.causal_high_vol_ic` | -0.04156 |
| `main.causal_low_vol_ic` | -0.04147 |
| `main.corr_log_float_mv` | -0.11940 |
| `main.corr_low_turn60` | -0.58730 |
| `main.corr_mom_230_20` | 0.06050 |
| `main.corr_ret5` | 0.00980 |
| `main.corr_rolling_beta60` | 0.21400 |
| `main.corr_vol10` | 0.38070 |
| `main.coverage` | 0.99380 |
| `main.daily_rank_autocorr` | 0.98710 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -4.55400 |
| `main.full_ic` | -0.02120 |
| `main.implied_turnover` | 5.11000 |
| `main.mean_ic` | -0.04149 |
| `main.nw_t10` | -7.15940 |
| `main.partial_ic` | -0.04306 |
| `main.partial_t` | -7.82800 |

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

- **[c1]**（置信度：`high`）原假设：在动态中证500可交易样本中，最近21日换手率样本标准差经当日行业去均值后，高值预测随后一周较高收益；同窗21日换手率均值作为对照，用于区分波动型与水平型换手机制，两者不可互换。
  - 依据：`main.mean_ic`、`challenge.mean_ic` · 适用范围：validation 期间 2020-01-16 至 2022-12-21，动态中证500可交易样本，周度预测。 · 边界限制：这是待检验原假设，不是实测结论；方向不可倒置。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）实测方向与原假设相反：主项原始IC为负，且NW t值显示较强负向证据；对照项原始IC同样为负，方向一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：validation 期间，主项与对照分别测量，未做联合控制。 · 边界限制：t值强度不改变原方向；对照同向不能证明主项有增量贡献。
- **[c3]**（置信度：`high`）完整控制后主项IC仍为负，full_ctrl_t10 显示负向证据；partial_ic 与 partial_t 亦为负。full_ic 的实际控制集合为行业、流通市值对数、ret5、vol10、low_turn60；partial_ic 对行业、流通市值对数、滚动 beta 做残差化。两套控制不嵌套，均未单独加入本题竞争因子。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：validation 期间，主项分别测量。 · 边界限制：两套控制不嵌套，不能据此证明独立增量或没有增量；未做联合控制。
- **[c5]**（置信度：`high`）组合换手为实测值；零倍费用超额为负，一倍费用超额更负，两倍费用超额进一步更负。按程序判据，主项方向不支持原假设，费后超额为负。
  - 依据：`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：validation 期间组合层面，单日收盘至收盘包含隔夜和日内。 · 边界限制：bt.turnover 是组合换手，不是因子换手；费用档位为组合层面实测，不能与因子换手混同。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）竞争机制假说：同窗换手率均值（水平型换手）可能承载与换手率标准差（波动型换手）相近或重叠的信息，两者在控制后可能相互吸收。该假说需在主项与竞争项的联合控制下比较增量；当前未执行联合控制，不能分配贡献。需注意：full_ic 与 partial_ic 中的 low_turn60、行业、流通市值对数、ret5、vol10、滚动 beta 属于风格/风险控制，不是主项与竞争项的联合检验。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：validation 期间，主项与对照分别测量。 · 边界限制：缺少主项与竞争项的联合控制与条件比较，不能识别机制，也不能宣称增量；风格控制不等同于主对照联合检验。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）风险暴露方面，主项与对照均与 low_turn60 呈较强负相关，与 vol10、rolling_beta60 呈正相关，与流通市值对数呈负相关；这些相关为样本相关性，不等于归因。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_log_float_mv`、`challenge.corr_low_turn60`、`challenge.corr_vol10`、`challenge.corr_rolling_beta60`、`challenge.corr_log_float_mv` · 适用范围：validation 期间样本相关性。 · 边界限制：相关不代表因果或归因；未做联合控制。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续需执行主项与竞争项的联合控制，并在相同费用档位下比较零倍、一倍、两倍费用超额，区分组合换手与因子换手，才能识别机制与增量。
  - 依据：`main.full_ic`、`challenge.mean_ic`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：拟议检验，尚未执行。 · 边界限制：拟议操作不计入已执行事实；缺任一测量不可比较。
