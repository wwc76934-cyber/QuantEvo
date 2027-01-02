# 中期动量的正收益天数一致性（温水煮青蛙效应）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期（如 20 至 60 日）累计涨跌幅结合日度正收益天数占比所刻画的“温水煮青蛙”式平滑连续上涨特征，与少数交易日暴涨驱动的跳跃式动量相比，是否具有更优的未来五日风险调整预测力？请设计反证并评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(ret(hfq_close, 20), rolling_std(ret(hfq_close, 1), 20)) * (safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20), 20) - safe_div(rolling_max(ret(hfq_close, 1), 20), rolling_sum(ret(hfq_close, 1), 20))))`
- **反证表达式**：`rank(ret(hfq_close, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -4.81% |
| `bt.beta` | 0.94100 |
| `bt.excess_0x` | -7.98% |
| `bt.excess_1x` | -12.85% |
| `bt.excess_2x` | -17.45% |
| `bt.ir` | -1.91250 |
| `bt.sharpe` | -0.22510 |
| `bt.turnover` | 20.89800 |
| `challenge.causal_high_vol_ic` | -0.07802 |
| `challenge.causal_low_vol_ic` | -0.01155 |
| `challenge.corr_log_float_mv` | 0.16260 |
| `challenge.corr_low_turn60` | -0.00080 |
| `challenge.corr_mom_230_20` | 0.00460 |
| `challenge.corr_ret5` | 0.43190 |
| `challenge.corr_rolling_beta60` | -0.01960 |
| `challenge.corr_vol10` | 0.18250 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.93090 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 14.08000 |
| `challenge.mean_ic` | -0.02796 |
| `challenge.nw_t10` | -2.05080 |
| `main.causal_high_vol_ic` | 0.03999 |
| `main.causal_low_vol_ic` | 0.00218 |
| `main.corr_log_float_mv` | -0.06030 |
| `main.corr_low_turn60` | 0.01400 |
| `main.corr_mom_230_20` | 0.01460 |
| `main.corr_ret5` | -0.16700 |
| `main.corr_rolling_beta60` | -0.02120 |
| `main.corr_vol10` | -0.13440 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.66130 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.00600 |
| `main.full_ic` | 0.00292 |
| `main.implied_turnover` | 19.78000 |
| `main.mean_ic` | 0.01151 |
| `main.nw_t10` | 2.17670 |
| `main.partial_ic` | 0.00963 |
| `main.partial_t` | 2.67900 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）若“温水煮青蛙”式平滑连续上涨质量分数携带独立于短期反转与波动率暴露的中期动量信息，则其未来五日收益预测力应在控制短期反转、波动率等变量后仍保持正向且显著；若该预测力主要源自短期反转或高波动暴露，则相对20日累计收益对照的增量应显著衰减。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，20日平滑上涨质量分数对未来5日收益的横截面预测 · 边界限制：该假设以主项与对照项的增量比较为检验框架，但主项与对照项均基于同一20日窗口，二者信息重叠可能使增量检验对控制变量集合敏感。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平滑上涨质量分数的平均秩相关为正且NW t(10)超过2，分期方向一致为正；但加入完整控制变量后残差IC仍为正而t值降至2以下，部分控制残差IC为正且t值超过2。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项在全样本与分期样本的IC、NW t统计及部分/完整控制残差 · 边界限制：完整控制残差IC虽为正但未达显著性门槛，不能据此断言平滑上涨质量具有独立于全部控制变量的增量信息；分期t值在2023-2024与2025均未单独超过2。
- **[c3]**（置信度：`high`）20日累计收益对照项的平均秩相关为负且NW t(10)显著为负，其与短期5日收益的相关为正、与10日波动率相关为正；主项与短期5日收益相关为负、与10日波动率相关为负，且主项与60日低换手代理的相关为正、对照项该相关接近零。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：主项与对照项在持有期收益、波动率与换手代理上的横截面相关结构 · 边界限制：相关结构仅刻画线性秩相关，不能排除非线性暴露或未观测风格因子的混杂；对照项负IC与主项正IC的符号差异提示二者并非简单同向替代。
- **[c4]**（置信度：`high`）主项回测在零成本、1倍与2倍交易成本下的超额收益均为负，年化收益与IR为负，换手水平较高；对照项隐含换手低于主项。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：主项组合在76次再平衡、含成本边界下的超额与换手表现 · 边界限制：回测超额为负意味着即使零成本下该信号的多空/多头组合也未跑赢基准，成本负担进一步放大亏损；换手估计依赖隐含换手口径，与实际成交滑点可能存在偏差。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义为增量检验且预期方向为正，但对照项观测到的平均秩相关与NW t(10)均为负，语义裁决为unknown；这提示主项的正向预测力可能并非来自相对20日累计收益的增量信息，而更可能由与短期反转、波动率及换手暴露相关的成分驱动，或对照项本身在样本期呈现反向动量。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：反证增量语义与主项预测力来源的竞争性解释 · 边界限制：反证语义裁决为unknown而非明确否定，对照项负IC可能反映样本期特定风格环境，不能直接等同于主项机制被证伪；需结合分期稳定性进一步判别。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects：完整控制残差IC未达显著门槛、1倍与2倍成本下超额均为负、历史第7项对照参考未通过，因此不能声称全部检验通过；主项预测力在完整控制后衰减，且成本后不可交易。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：门禁裁决与成本后可行性评估 · 边界限制：门禁为多条件合取，单项未过即整体拒绝；但拒绝结论针对当前控制变量集合与成本假设，不排除在更精细的中性化或更低换手实现下重新检验。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更严格的中性化框架下（如行业与市值中性、剔除短期反转与波动率暴露）重估平滑上涨质量分数的增量IC，并采用换手惩罚或信号平滑降低换手后重新评估1倍与2倍成本下的超额，同时检验对照项负IC是否由样本期反向动量驱动。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.turnover`、`challenge.mean_ic`、`main.corr_low_turn60` · 适用范围：增量信息与成本可行性的后续验证设计 · 边界限制：后续检验需避免在同一留出样本上反复调参导致过拟合；换手平滑可能削弱信号时效性，需权衡预测力与可交易性。
