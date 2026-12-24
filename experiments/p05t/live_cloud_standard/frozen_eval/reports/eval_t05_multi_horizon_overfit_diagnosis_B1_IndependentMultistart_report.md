# 高频条件切换因子的样本内拟合与跨期稳健性诊断（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，用极短窗口（5日）收益率偏离叠加波动状态条件切换构造反转因子，往往在探索期录得较高指标但在跨期发生剧烈衰减。请研究如何通过结构简约化与跨分期一致性诊断，识别高样本外衰减风险并比较简约版本与条件切换版本的跨期稳健性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(safe_div(rolling_std(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 120)) > 1, -1 * ts_rank(ret(hfq_close, 5), 20), -0.5 * ts_rank(ret(hfq_close, 5), 20)))`
- **反证表达式**：`rank(rolling_mean(-1 * ts_rank(ret(hfq_close, 5), 20), 3))`
- **回看窗口 / 最小截面 / 成员口径**：主 121 / 反证 27 / 联合 121 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.20% |
| `bt.beta` | 0.92750 |
| `bt.excess_0x` | 3.28% |
| `bt.excess_1x` | -2.78% |
| `bt.excess_2x` | -8.47% |
| `bt.ir` | -0.32760 |
| `bt.sharpe` | 0.28760 |
| `bt.turnover` | 23.15430 |
| `challenge.causal_high_vol_ic` | 0.04267 |
| `challenge.causal_low_vol_ic` | -0.00774 |
| `challenge.corr_log_float_mv` | -0.01210 |
| `challenge.corr_low_turn60` | -0.00460 |
| `challenge.corr_mom_230_20` | 0.00400 |
| `challenge.corr_ret5` | -0.72660 |
| `challenge.corr_rolling_beta60` | -0.01100 |
| `challenge.corr_vol10` | -0.00660 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.88260 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 28.51000 |
| `challenge.mean_ic` | 0.00470 |
| `challenge.nw_t10` | 0.44120 |
| `main.causal_high_vol_ic` | 0.04281 |
| `main.causal_low_vol_ic` | 0.00326 |
| `main.corr_log_float_mv` | -0.02760 |
| `main.corr_low_turn60` | 0.02470 |
| `main.corr_mom_230_20` | -0.00020 |
| `main.corr_ret5` | -0.73380 |
| `main.corr_rolling_beta60` | -0.03330 |
| `main.corr_vol10` | -0.13260 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.70260 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.23900 |
| `main.full_ic` | -0.00104 |
| `main.implied_turnover` | 25.82000 |
| `main.mean_ic` | 0.01302 |
| `main.nw_t10` | 1.52140 |
| `main.partial_ic` | 0.01512 |
| `main.partial_t` | 3.43500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，5日极短窗口收益偏离（反转）在探索期可能因短期噪声与波动状态切换条件而录得较高IC，但条件切换结构对波动状态阈值高度敏感，跨期易剧烈衰减；以无条件平滑收盘反转（对5日收益做横截面排名并做轻度时间平滑）作为简约对照，若条件切换版本在探索集全控制残差IC与0x/1x成本拖累上不能稳定优于简约版本，则说明复杂条件切换缺乏真实跨期稳健性，应优先保留简约反转结构。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`challenge.mean_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，5日反转与波动状态条件切换结构 · 边界限制：该假设为待检验命题，不能由当前单次评估直接确证；条件切换结构的阈值敏感性需通过参数扰动与跨分期一致性诊断进一步验证。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（条件切换反转）在评估窗口内的平均秩相关IC为正，但NW t(10)未达到常规显著性门槛；全控制残差IC为负且其t值未通过显著性检验，说明在完整控制变量集下主项的超额预测信息不稳健。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项条件切换反转因子，评估窗口2023-01-09至2025-12-23，717个交易日 · 边界限制：部分控制残差IC为正且显著，但完整控制后符号反转，提示结果对控制变量集敏感；不能据此推断唯一因果机制。
- **[c3]**（置信度：`high`）主项在0x成本下超额为正，但在1x与2x交易成本下超额均为负；换手率处于较高水平，成本拖累是主项净超额转负的直接来源之一。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项回测，76次调仓，评估窗口内 · 边界限制：成本假设为线性比例模型，未考虑冲击成本非线性与容量约束；换手与成本拖累的数值关系为描述性事实，不构成因果证明。
- **[c4]**（置信度：`high`）简约对照（无条件平滑收盘反转）的平均秩相关IC为正但NW t(10)不显著，换手与隐含换手均高于主项，日度排名自相关高于主项；其与5日收益的相关性绝对值高于主项。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.implied_turnover`、`challenge.daily_rank_autocorr`、`challenge.corr_ret5` · 适用范围：简约对照因子，评估窗口2023-01-09至2025-12-23，717个交易日 · 边界限制：简约对照未做完整控制残差检验的同等披露，比较结论受可用指标集限制；换手差异可能受平滑窗口与排名构造方式影响。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项与简约对照在分期上均呈现2025年IC高于2023-2024年的模式，且两者与5日收益的相关性均较强；这提示主项探索期较高指标可能部分来自短期反转暴露与分期样本差异，而非条件切换结构本身的增量信息，条件切换的增量贡献需与简约反转暴露竞争解释。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.corr_ret5`、`challenge.corr_ret5`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：主项与简约对照的跨分期表现及与短期收益暴露的比较 · 边界限制：分期样本长度不等（2023-2024为480天，2025为237天），分期IC差异可能受样本量与市场状态影响；反证语义裁决为unknown，不能据此确认或排除条件切换的增量作用。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t(10)、完整控制残差IC、1x与2x成本超额等多项门槛未通过，因此不能声称条件切换版本跨期稳健或全部通过检验；同时反证语义裁决为unknown，反证结果仅作稳健性参考，不替代正向挑战结论。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.nw_t10` · 适用范围：E_T-1.0统一协议下的门禁与反证语义裁决 · 边界限制：门禁为固定阈值规则，未通过不等于因子完全无效；反证语义unknown意味着稳健性证据不充分，需补充独立检验。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应在独立样本外区间对条件切换阈值做参数扰动与跨分期一致性诊断，并在相同控制变量集与相同成本假设下对主项与简约对照做配对比较，以检验简约反转结构是否在跨期稳健性上优于条件切换版本。
  - 依据：`main.full_ic`、`challenge.mean_ic`、`bt.excess_1x`、`bt.turnover` · 适用范围：后续独立样本外验证设计 · 边界限制：当前评估窗口与数据切片有限，未来测试需避免使用已用于探索的同一区间，并控制多重检验带来的过拟合风险。
