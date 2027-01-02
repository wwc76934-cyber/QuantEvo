# 中期上涨日成交金额占总成交金额之比（主动资金流入代理）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内收盘上涨日的成交金额总和占全部交易日成交金额总和之比（区分资金净流入累积与资金净流出派发），在剥离短期反转、换手率与市值暴露后，是否具有可交易的五日预测价值？请设计下跌日成交额占比或纯成交额增长作为反证并评估真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_sum(where(sign(delta(hfq_close, 1)) < 0, safe_div(amount, rolling_mean(amount, 120)), 0), 60), rolling_sum(safe_div(amount, rolling_mean(amount, 120)), 60)))`
- **反证表达式**：`rank(safe_div(delta(amount, 20), rolling_mean(amount, 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 179 / 反证 21 / 联合 179 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.29% |
| `bt.beta` | 0.97920 |
| `bt.excess_0x` | -1.77% |
| `bt.excess_1x` | -4.52% |
| `bt.excess_2x` | -7.19% |
| `bt.ir` | -0.57900 |
| `bt.sharpe` | 0.19230 |
| `bt.turnover` | 10.94070 |
| `challenge.causal_high_vol_ic` | -0.05737 |
| `challenge.causal_low_vol_ic` | -0.00789 |
| `challenge.corr_log_float_mv` | 0.03030 |
| `challenge.corr_low_turn60` | 0.05470 |
| `challenge.corr_mom_230_20` | -0.07220 |
| `challenge.corr_ret5` | 0.28190 |
| `challenge.corr_rolling_beta60` | -0.01680 |
| `challenge.corr_vol10` | 0.20230 |
| `challenge.coverage` | 0.98080 |
| `challenge.daily_rank_autocorr` | 0.61190 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 21.59000 |
| `challenge.mean_ic` | -0.02011 |
| `challenge.nw_t10` | -2.27400 |
| `main.causal_high_vol_ic` | 0.01332 |
| `main.causal_low_vol_ic` | -0.00433 |
| `main.corr_log_float_mv` | -0.11320 |
| `main.corr_low_turn60` | 0.06730 |
| `main.corr_mom_230_20` | -0.12930 |
| `main.corr_ret5` | -0.15740 |
| `main.corr_rolling_beta60` | 0.03050 |
| `main.corr_vol10` | -0.04050 |
| `main.coverage` | 0.98080 |
| `main.daily_rank_autocorr` | 0.97540 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.64300 |
| `main.full_ic` | -0.00354 |
| `main.implied_turnover` | 5.11000 |
| `main.mean_ic` | 0.00003 |
| `main.nw_t10` | 0.00410 |
| `main.partial_ic` | 0.00174 |
| `main.partial_t` | 0.29700 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，过去60个交易日收盘下跌日成交额占比（经120日成交额均值标准化后滚动求和）若反映资金净流出/派发累积，则其与未来5日收益应呈负相关；剥离5日短期反转、60日换手率与市值暴露后残差IC仍应显著为负，且费后超额转正，方支持其具备可交易五日预测价值。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口，5日预测周期 · 边界限制：该假设为待检验命题，本报告仅以程序化门禁结果评估，未对经济机制作独立识别。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项因子在样本外窗口的平均秩相关接近零且不显著，Newey-West t统计量亦不显著；分期看2023-2024与2025两段方向不一致，未形成稳定的负向预测关系。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项因子全样本外窗口及分期 · 边界限制：平均秩相关与t值均未达历史门禁阈值，分期方向不一致提示信号不稳定。
- **[c3]**（置信度：`high`）在剥离5日短期反转、60日换手率与市值暴露后，主项因子的部分控制残差IC与完整控制残差IC均未呈现显著正值，完整控制残差t统计量为负且不显著；因此无法支持“剥离反转与流动性/规模暴露后仍具正向五日预测价值”的论断。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项因子控制残差检验 · 边界限制：残差IC符号与显著性均未通过正向门禁，且完整控制残差方向为负，与假设方向相反。
- **[c4]**（置信度：`high`）回测层面，主项因子在零成本、1倍与2倍交易成本下的超额收益均为负，且随成本上升进一步恶化；换手负担较高，隐含换手与回测换手均处于较高水平，费后超额无法转正。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项因子回测（76次调仓，2023-01-16至2025-12-22执行） · 边界限制：零成本超额已为负，成本敏感性分析显示交易成本进一步侵蚀收益，不支持可交易性。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（20日成交额变化率）在方向语义上呈显著负向平均秩相关与负向Newey-West t统计量，语义判定为方向对齐；该反证结果说明纯成交额增长维度亦表现为负向预测，与主项假设所依赖的“下跌日占比负向、反向承接正向”叙事并不一致，构成对主项机制解释的竞争性证据。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10`、`challenge.implied_turnover` · 适用范围：反证因子方向语义检验 · 边界限制：反证语义判定与历史七门禁参考相互独立，反证显著为负仅说明方向对齐，不替代主项正向门禁结论。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）主项因子与短期反转、换手率、市值等暴露存在一定相关性，且日度秩自相关较高，信号可能部分承载既有风格暴露；同时程序化裁决为拒绝，历史七门禁全部未通过，因此不能声称该因子通过全部检验或具备唯一机制解释。
  - 依据：`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_log_float_mv`、`main.daily_rank_autocorr`、`main.corr_mom_230_20` · 适用范围：主项因子暴露结构与门禁裁决 · 边界限制：相关性为线性秩相关，不能完全排除非线性暴露；裁决为拒绝意味着所有正向门禁均未通过。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同成分股池上复核主项因子在控制残差后的方向稳定性，并检验下跌日成交额占比与上涨日成交额占比的对称性，以及在不同换手约束下的费后表现，以区分真实资金流机制与风格代理。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.turnover`、`challenge.mean_ic` · 适用范围：后续研究设计 · 边界限制：当前样本外窗口与门禁结果不支持该因子直接进入交易策略。
