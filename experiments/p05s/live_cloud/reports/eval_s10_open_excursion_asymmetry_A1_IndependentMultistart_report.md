# 开盘后向上冲高幅度与向下探底幅度的不对称比（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股盘中相对开盘价的最大向上冲高幅度 (high/open - 1) 与最大向下探底幅度 (1 - low/open) 之间的中期不对称差值，是否反映了盘中买盘/卖盘主动冲击的持续失衡并对未来五日收益具备独立预测力？请设计反证并检验双周换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_sum(amount * ((hfq_high / hfq_open - 1) - (1 - hfq_low / hfq_open)), 20), rolling_sum(amount * turn, 20)))`
- **反证表达式**：`rank(safe_div(rolling_sum(amount * ((hfq_high / hfq_open - 1) - (1 - hfq_low / hfq_open)), 10), rolling_sum(amount * turn, 10)) * safe_div(rolling_mean(turn, 10), rolling_mean(turn, 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.59% |
| `bt.beta` | 0.83190 |
| `bt.excess_0x` | 0.23% |
| `bt.excess_1x` | -3.33% |
| `bt.excess_2x` | -6.78% |
| `bt.ir` | -0.43060 |
| `bt.sharpe` | 0.28610 |
| `bt.turnover` | 14.01510 |
| `challenge.causal_high_vol_ic` | -0.07658 |
| `challenge.causal_low_vol_ic` | -0.00479 |
| `challenge.corr_log_float_mv` | 0.10710 |
| `challenge.corr_low_turn60` | 0.00390 |
| `challenge.corr_mom_230_20` | -0.00720 |
| `challenge.corr_ret5` | 0.44700 |
| `challenge.corr_rolling_beta60` | 0.03810 |
| `challenge.corr_vol10` | 0.20440 |
| `challenge.coverage` | 0.99800 |
| `challenge.daily_rank_autocorr` | 0.86720 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 24.12000 |
| `challenge.mean_ic` | -0.02251 |
| `challenge.nw_t10` | -2.26090 |
| `main.causal_high_vol_ic` | -0.06481 |
| `main.causal_low_vol_ic` | -0.00023 |
| `main.corr_log_float_mv` | 0.13720 |
| `main.corr_low_turn60` | 0.02140 |
| `main.corr_mom_230_20` | -0.01990 |
| `main.corr_ret5` | 0.28670 |
| `main.corr_rolling_beta60` | 0.04030 |
| `main.corr_vol10` | 0.19980 |
| `main.coverage` | 0.99800 |
| `main.daily_rank_autocorr` | 0.92690 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.01900 |
| `main.full_ic` | -0.00010 |
| `main.implied_turnover` | 13.64000 |
| `main.mean_ic` | -0.01617 |
| `main.nw_t10` | -1.78870 |
| `main.partial_ic` | -0.00856 |
| `main.partial_t` | -1.37000 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，按成交额加权累积并以同期换手率归一化的盘中最大上冲与最大下探幅度之差，若刻画单位换手承载的主动买卖冲击持续失衡，则其与未来五日收益应呈正相关，且在控制换手成本后预测力仍应存在。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：动态中证500成分股，20日滚动窗口，未来5日收益预测 · 边界限制：该假设为待检验命题，本身不构成经验结论；检验结果见后续经验事实。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且未达到正向显著性门槛，Newey-West t统计量同样为负且未达显著；分期看两个子区间方向一致为负。完整控制残差IC接近零且为负，t统计量为负，未通过残差显著性门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号在评估窗口内的全样本与分期表现 · 边界限制：仅反映样本内统计关系，不能据此推断因果机制；分期方向一致性为负，与假设预期方向相反。
- **[c3]**（置信度：`high`）回测层面，零成本超额为正但幅度有限，1倍与2倍交易成本下超额均转为负值，信息比率与夏普比率偏低，换手率处于较高水平，显示换手负担对净收益形成明显侵蚀。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`bt.ann_return`、`bt.beta` · 适用范围：双周换手成本检验与回测绩效 · 边界限制：回测结果依赖成本假设与再平衡频率设定，未覆盖其他成本结构或执行滑点情形。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证检验的语义判定为方向相反：反证项平均秩相关与Newey-West t统计量均为负且显著，与假设预期的正向稳健性不符。这提示主项所观察到的负向关系可能并非源于主动买卖冲击失衡的持续预测，而更可能由换手率或波动率等混杂维度驱动，或该构造在反证口径下方向本身不稳定。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_low_turn60` · 适用范围：反证语义与竞争性解释 · 边界限制：反证语义判定仅说明方向不符，不能单独确定具体混杂来源；相关项为横截面相关，非因果识别。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为拒绝，历史七项门槛均未通过，因此不能声称该信号在任一门槛上成立；同时主项与反证项的日度秩自相关较高，信号持续性可能放大换手成本，且覆盖度接近满覆盖但样本仅限动态中证500成分股，外推性受限。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.coverage`、`challenge.coverage`、`main.days`、`challenge.days`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：裁决结论与样本边界 · 边界限制：裁决为程序化输出，未涵盖样本外或其它市场结构的稳健性。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更严格的中性化框架下，对换手率、波动率与短期反转进行正交化后重新检验该不对称差值的增量预测力，并在不同再平衡频率与成本假设下复核净超额是否稳定。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_ret5`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续研究设计建议 · 边界限制：属于研究建议而非已验证结论，需新数据与新检验支持。
