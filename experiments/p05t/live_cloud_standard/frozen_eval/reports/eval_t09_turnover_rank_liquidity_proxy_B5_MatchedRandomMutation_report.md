# 换手率时序分位（ts_rank(turn)）相对静态低换手风格的剥离检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当日换手率在其过去中期窗口内的时序百分位（ts_rank(turn, N)），在控制静态低换手因子（low_turn60）与市值后，是否仍具独立于静态流动性风格的预测能力？若被风格完全吸收请诚实判定为伪 Alpha。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(ts_rank(turn, 230), 20))`
- **反证表达式**：`neutral(rolling_mean(ts_rank(turn, 120), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 249 / 反证 139 / 联合 249 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 10.29% |
| `bt.beta` | 1.08600 |
| `bt.excess_0x` | 3.58% |
| `bt.excess_1x` | 0.97% |
| `bt.excess_2x` | -1.57% |
| `bt.ir` | 0.22200 |
| `bt.sharpe` | 0.42350 |
| `bt.turnover` | 9.86780 |
| `challenge.causal_high_vol_ic` | -0.02588 |
| `challenge.causal_low_vol_ic` | -0.01853 |
| `challenge.corr_log_float_mv` | 0.03510 |
| `challenge.corr_low_turn60` | -0.07770 |
| `challenge.corr_mom_230_20` | 0.00170 |
| `challenge.corr_ret5` | 0.02440 |
| `challenge.corr_rolling_beta60` | -0.00230 |
| `challenge.corr_vol10` | 0.23170 |
| `challenge.coverage` | 0.97250 |
| `challenge.daily_rank_autocorr` | 0.99400 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.47000 |
| `challenge.mean_ic` | -0.02034 |
| `challenge.nw_t10` | -3.11050 |
| `main.causal_high_vol_ic` | -0.02220 |
| `main.causal_low_vol_ic` | -0.02089 |
| `main.corr_log_float_mv` | 0.06000 |
| `main.corr_low_turn60` | -0.15220 |
| `main.corr_mom_230_20` | 0.06710 |
| `main.corr_ret5` | 0.01680 |
| `main.corr_rolling_beta60` | 0.02950 |
| `main.corr_vol10` | 0.24540 |
| `main.coverage` | 0.97250 |
| `main.daily_rank_autocorr` | 0.99550 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.58900 |
| `main.full_ic` | -0.00313 |
| `main.implied_turnover` | 4.12000 |
| `main.mean_ic` | -0.02121 |
| `main.nw_t10` | -3.19600 |
| `main.partial_ic` | -0.01773 |
| `main.partial_t` | -3.17200 |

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

- **[c1]**（置信度：`high`）若换手率时序百分位在 230 日中期窗口平滑后仍携带独立信息，则行业中性化信号在控制 low_turn60 与市值后应保留负向残差 IC；若残差 IC 衰减至接近 0，则该信号被静态低换手与流动性风格完全吸收，属伪 Alpha。
  - 依据：`main.full_ic`、`main.partial_ic`、`main.corr_low_turn60` · 适用范围：主项信号 neutral(rolling_mean(ts_rank(turn,230),20))，样本为动态中证500成分股，评估窗口 2023-01-09 至 2025-12-23。 · 边界限制：该假设为待检验命题，其成立与否取决于残差 IC 与显著性；本论断仅陈述检验逻辑，不预判结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且统计显著，方向与假设预期的负向一致；分期看两个子区间方向一致为负。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与两个子区间（2023_2024、2025）的 IC 与 NW t(10)。 · 边界限制：负向 IC 本身不构成独立 Alpha 的证据，需结合残差 IC 与成本后超额判断。
- **[c3]**（置信度：`high`）在仅控制部分风格时主项残差 IC 仍为负且显著，但在完整控制 low_turn60 与市值后，残差 IC 绝对值大幅收缩且 t 值不再显著，说明静态低换手与流动性风格吸收了绝大部分预测信息。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_low_turn60` · 适用范围：主项部分控制与完整控制残差 IC 及对应 t 值，以及信号与 low_turn60 的相关性。 · 边界限制：残差 IC 收缩至接近 0 表明信息被风格吸收，但不能排除其他未纳入控制变量的解释；控制变量集合有限。
- **[c4]**（置信度：`high`）回测层面，主项在零成本下超额为正，但在 1x 成本下超额大幅收窄，在 2x 成本下超额转为负；同时换手率水平较高，成本对净超额构成实质侵蚀。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项回测的超额收益、换手与风险调整指标，评估窗口内 76 次调仓。 · 边界限制：成本假设为线性倍增的简化设定，未刻画冲击成本与容量约束；超额转负仅说明在该成本设定下不具经济可行性。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证对照（120 日窗口）的观测 IC 为负且显著，与反证语义预期的正向相反，语义判定为 opposed；这表明短窗口版本同样表现为负向预测，而非对主项负向信号的独立正向佐证，因此不能据此宣称主项通过了稳健性反证。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`challenge.corr_vol10` · 适用范围：反证项 neutral(rolling_mean(ts_rank(turn,120),20)) 的 IC、t 值与风格相关性。 · 边界限制：反证语义判定与历史七门参考严格分离；opposed 结果可能反映窗口长度差异或方向设定问题，需进一步诊断而非直接归因。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为 rejects，历史七项门禁均未通过；因此不能声称该信号在控制静态低换手与市值后具备独立预测能力，也不能声称其在成本后具备正超额。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.mean_ic` · 适用范围：E_T-1.0 程序化裁决与历史门禁结果。 · 边界限制：裁决基于当前样本切分与控制变量集合；结论限于本评估窗口与给定公式，不外推至其他市场或参数设定。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可检验更长平滑窗口或非线性换手率变换是否能在完整控制下保留显著残差 IC，并评估在更严格成本与容量约束下的净超额稳健性。
  - 依据：`main.full_ic`、`main.partial_ic`、`bt.excess_2x`、`bt.turnover` · 适用范围：信号构造与成本设定的扩展检验方向。 · 边界限制：属研究建议，未在本次评估中执行；结果不确定。
