# 收盘收益率波动率期限斜率与聚集持续性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股短期收盘收益率波动率与中长期波动率之比所刻画的波动聚集/风险状态斜率，是否比静态波动水平更能稳健预测未来五日收益？请重点检验其相对传统 10 日波动率与换手的增量残差，并在控制双周换手成本的前提下分析不同市场波动环境下的表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(ts_rank(turn, 20) < 0.8, log(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 40))) - rolling_mean(log(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 40))), 20), 0))`
- **反证表达式**：`rank(where(ts_rank(turn, 20) < 0.8, log(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 40))) - rolling_mean(log(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 40))), 20) - 0.5 * rolling_std(ret(hfq_close, 1), 10), 0))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -4.26% |
| `bt.beta` | 0.91880 |
| `bt.excess_0x` | -6.89% |
| `bt.excess_1x` | -12.35% |
| `bt.excess_2x` | -17.49% |
| `bt.ir` | -1.74830 |
| `bt.sharpe` | -0.20260 |
| `bt.turnover` | 23.22910 |
| `challenge.causal_high_vol_ic` | -0.00981 |
| `challenge.causal_low_vol_ic` | 0.00218 |
| `challenge.corr_log_float_mv` | -0.00550 |
| `challenge.corr_low_turn60` | 0.02170 |
| `challenge.corr_mom_230_20` | -0.01490 |
| `challenge.corr_ret5` | 0.14240 |
| `challenge.corr_rolling_beta60` | -0.01380 |
| `challenge.corr_vol10` | 0.07510 |
| `challenge.coverage` | 0.99750 |
| `challenge.daily_rank_autocorr` | 0.60000 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.80000 |
| `challenge.mean_ic` | -0.00078 |
| `challenge.nw_t10` | -0.12740 |
| `main.causal_high_vol_ic` | -0.00937 |
| `main.causal_low_vol_ic` | 0.00150 |
| `main.corr_log_float_mv` | -0.00450 |
| `main.corr_low_turn60` | 0.01630 |
| `main.corr_mom_230_20` | -0.01340 |
| `main.corr_ret5` | 0.13920 |
| `main.corr_rolling_beta60` | -0.00920 |
| `main.corr_vol10` | 0.08250 |
| `main.coverage` | 0.99750 |
| `main.daily_rank_autocorr` | 0.59780 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.64600 |
| `main.full_ic` | 0.00215 |
| `main.implied_turnover` | 25.83000 |
| `main.mean_ic` | -0.00118 |
| `main.nw_t10` | -0.19410 |
| `main.partial_ic` | -0.00089 |
| `main.partial_t` | -0.25200 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，短期收盘收益波动率相对中长期波动率的上升斜率（波动聚集/风险状态切换）包含超越静态10日波动率与换手率的增量信息；当个股换手未处于极端高位且市场整体波动处于中低环境时，该斜率正向预测未来五日收益，而在高换手或高市场波动环境中该预测被成本与噪声侵蚀。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，未来五日收益预测 · 边界限制：该假设在本样本中未获支持：主项与反证项的平均秩相关均为负且不显著，完整控制残差虽为正但t值远低于常规阈值，且回测在0x/1x/2x成本下超额均为负。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且统计上不显著（NW t(10)为负且绝对值远低于2），分期方向不一致：2023-2024子期为负，2025子期转正但同样不显著；部分控制残差IC为负且t值接近零，完整控制残差IC转为正值但t值仍远低于2，说明在控制静态波动率与换手后未见稳健的增量预测力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在评估窗口内的秩相关与残差检验 · 边界限制：完整控制残差IC符号与部分控制残差相反，提示控制变量集合对残差符号敏感；分期样本量不均衡（2023-2024约480天，2025约237天）。
- **[c3]**（置信度：`high`）回测层面，主项策略在0x、1x与2x交易成本下的超额收益均为负，且随成本倍数上升而进一步恶化；年化收益为负、信息比与夏普为负，换手率处于较高水平，隐含换手亦高，表明换手负担在成本假设下对策略表现构成实质拖累。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项策略回测（76次再平衡，2023-01-16至2025-12-22执行） · 边界限制：回测结果依赖成本假设与再平衡频率设定；换手率与隐含换手为程序统计口径，未区分个股层面换手分布。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义（incremental，预期方向为正）下，扣除静态10日波动率后的反证项平均秩相关为负且NW t(10)为负但不显著，语义裁决为unknown；这提示主项与静态波动率高度相关（主项与10日波动率秩相关为正且量级明显），观测到的弱信号可能主要反映静态波动水平而非波动聚集斜率本身的增量信息，但该反证未给出显著反向证据，故不能据此断定增量信息为零。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`challenge.corr_vol10` · 适用范围：反证项增量语义检验与主项-静态波动率相关性 · 边界限制：反证语义裁决为unknown，既未确认也未否定增量假设；相关性为全样本秩相关，未做条件分层。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过，因此不能声称该信号在任一门槛上达标；同时主项与低换手代理的秩相关为正，按协议语义指向更低原始换手，与高换手侵蚀假设的方向需谨慎解读，且日度秩自相关处于中等偏高水平，提示信号持续性可能放大换手成本。
  - 依据：`main.corr_low_turn60`、`challenge.corr_low_turn60`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.coverage` · 适用范围：门禁裁决与信号结构特征 · 边界限制：门禁为程序化阈值判定，不替代经济显著性评估；覆盖率接近满覆盖但样本仅覆盖单一指数与有限窗口。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续检验应在明确的市场波动分层（高/低市场波动环境）与个股换手分层下分别估计主项与反证项的残差IC，并检验残差符号在分层间是否稳定，以区分波动聚集斜率与静态波动水平的贡献。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：条件分层增量检验设计 · 边界限制：现有因果分层IC在高波动环境下为负、低波动环境下为正但量级很小，尚不足以支撑分层结论。
