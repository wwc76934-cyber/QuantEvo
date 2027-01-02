# 高频条件切换因子的样本内拟合与跨期稳健性诊断（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，用极短窗口（5日）收益率偏离叠加波动状态条件切换构造反转因子，往往在探索期录得较高指标但在跨期发生剧烈衰减。请研究如何通过结构简约化与跨分期一致性诊断，识别高样本外衰减风险并比较简约版本与条件切换版本的跨期稳健性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-1 * rolling_mean(ret(hfq_close, 5) - rolling_mean(ret(hfq_close, 5), 120), 120))`
- **反证表达式**：`neutral(-1 * rolling_mean(ret(hfq_close, 5) - rolling_mean(ret(hfq_close, 5), 60), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 244 / 反证 124 / 联合 244 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.61% |
| `bt.beta` | 1.02680 |
| `bt.excess_0x` | -2.15% |
| `bt.excess_1x` | -4.22% |
| `bt.excess_2x` | -6.25% |
| `bt.ir` | -0.44140 |
| `bt.sharpe` | 0.19530 |
| `bt.turnover` | 8.22640 |
| `challenge.causal_high_vol_ic` | 0.04249 |
| `challenge.causal_low_vol_ic` | 0.00746 |
| `challenge.corr_log_float_mv` | -0.02310 |
| `challenge.corr_low_turn60` | 0.03610 |
| `challenge.corr_mom_230_20` | 0.09390 |
| `challenge.corr_ret5` | -0.13350 |
| `challenge.corr_rolling_beta60` | -0.02780 |
| `challenge.corr_vol10` | -0.11350 |
| `challenge.coverage` | 0.99870 |
| `challenge.daily_rank_autocorr` | 0.99240 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 6.86000 |
| `challenge.mean_ic` | 0.01610 |
| `challenge.nw_t10` | 2.05400 |
| `main.causal_high_vol_ic` | 0.03324 |
| `main.causal_low_vol_ic` | 0.01285 |
| `main.corr_log_float_mv` | -0.04100 |
| `main.corr_low_turn60` | 0.07150 |
| `main.corr_mom_230_20` | 0.08740 |
| `main.corr_ret5` | -0.08530 |
| `main.corr_rolling_beta60` | -0.02960 |
| `main.corr_vol10` | -0.11850 |
| `main.coverage` | 0.99870 |
| `main.daily_rank_autocorr` | 0.99610 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.42100 |
| `main.full_ic` | 0.00928 |
| `main.implied_turnover` | 3.46000 |
| `main.mean_ic` | 0.01788 |
| `main.nw_t10` | 2.05780 |
| `main.partial_ic` | 0.01631 |
| `main.partial_t` | 2.45600 |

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

- **[c1]**（置信度：`medium`）将5日收益偏离的平滑窗口与基准窗口同步拉长至120日，可在保留行业中性后残差反转信息的同时降低换手与交易成本拖累，从而缓解跨期衰减风险。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股、2023-01-09至2025-12-23评估窗口 · 边界限制：该假设仅得到部分支持：主项IC与部分控制残差IC为正，但完整控制残差IC未达显著，且成本后超额为负，不能据此认定稳健性已实现。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（120日平滑与120日基准）在评估窗口内平均秩相关为正且NW t(10)超过2，分期方向一致为正；但完整控制残差IC为正而t值未达2，1x与2x成本下超额均为负，程序化门禁裁决为rejects。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：主项全样本评估窗口 · 边界限制：主项未通过完整控制残差与成本后超额两项门禁，不能声称全部通过；分期方向一致仅指符号一致，不代表各期显著。
- **[c3]**（置信度：`high`）主项换手与隐含换手均低于挑战项，但两者换手水平仍偏高；主项在1x与2x成本下的超额均为负，说明成本拖累未被窗口拉长完全消除。
  - 依据：`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：主项与挑战项回测换手及成本情景 · 边界限制：换手下降是相对挑战项而言，绝对水平仍高；成本后超额为负，不能将换手改善等同于可交易性改善。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）挑战项（60日平滑与60日基准）平均IC与NW t(10)为正，反证语义判定为aligned，但其分期IC在2023-2024与2025之间差异明显，且换手与隐含换手高于主项；因此挑战项的正向表现可能部分反映分期结构差异而非稳定跨期信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.implied_turnover`、`challenge.daily_rank_autocorr` · 适用范围：挑战项与主项跨分期对比 · 边界限制：反证语义仅用于稳健性方向判断，不替代门禁裁决；分期差异也可能源于样本长度与市场状态变化，不能据此断定衰减机制。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与挑战项均存在与短周期收益、波动及动量等因子的相关性，且完整控制后残差IC显著性不足，提示观测到的IC可能部分来自未完全剥离的风格暴露；同时评估窗口仅覆盖有限分期，跨期一致性诊断的统计功效有限。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_mom_230_20`、`main.full_ctrl_t10`、`main.partial_t` · 适用范围：主项因子暴露与残差检验 · 边界限制：相关性为全样本统计，不能直接归因；分期样本天数有限，分期t值解释需谨慎。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应在更长样本与更多独立分期上，对120日与60日版本做同步的换手约束、成本敏感性与完整控制残差检验，并比较分期IC稳定性，以区分窗口拉长的真实稳健性改善与样本期偶然性。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`bt.turnover`、`main.full_ic` · 适用范围：跨分期稳健性诊断设计 · 边界限制：当前证据仅支持提出检验方向，尚不能给出窗口拉长必然降低样本外衰减的结论。
