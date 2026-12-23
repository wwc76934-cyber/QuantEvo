# 隔夜跳空后的日内回吐耦合强度（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股在发生隔夜跳空后当日日内收益朝相反方向回吐的耦合强度（即隔夜涨跌与同日日内修正的负向协同关系）是否具有独立于传统短期反转与换手率的五日预测价值？请自主设计可证伪假设、低换手表达、具有明确金融语义的反证实验，并检验真实双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5) - spearman_corr(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5), turn, 20))`
- **反证表达式**：`rank(rolling_mean(corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5) - spearman_corr(rolling_mean(corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5), turn, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 44 / 反证 44 / 联合 44 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -1.07% |
| `bt.beta` | 0.95230 |
| `bt.excess_0x` | -4.77% |
| `bt.excess_1x` | -9.43% |
| `bt.excess_2x` | -13.86% |
| `bt.ir` | -1.49870 |
| `bt.sharpe` | -0.04990 |
| `bt.turnover` | 19.24480 |
| `challenge.causal_high_vol_ic` | 0.01874 |
| `challenge.causal_low_vol_ic` | 0.00335 |
| `challenge.corr_log_float_mv` | -0.00790 |
| `challenge.corr_low_turn60` | -0.03840 |
| `challenge.corr_mom_230_20` | -0.02100 |
| `challenge.corr_ret5` | 0.00200 |
| `challenge.corr_rolling_beta60` | 0.04030 |
| `challenge.corr_vol10` | 0.05780 |
| `challenge.coverage` | 0.99780 |
| `challenge.daily_rank_autocorr` | 0.96960 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 17.26000 |
| `challenge.mean_ic` | 0.00715 |
| `challenge.nw_t10` | 1.34230 |
| `main.causal_high_vol_ic` | -0.01874 |
| `main.causal_low_vol_ic` | -0.00335 |
| `main.corr_log_float_mv` | 0.00790 |
| `main.corr_low_turn60` | 0.03840 |
| `main.corr_mom_230_20` | 0.02100 |
| `main.corr_ret5` | -0.00200 |
| `main.corr_rolling_beta60` | -0.04030 |
| `main.corr_vol10` | -0.05780 |
| `main.coverage` | 0.99780 |
| `main.daily_rank_autocorr` | 0.96960 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.93200 |
| `main.full_ic` | -0.00645 |
| `main.implied_turnover` | 17.26000 |
| `main.mean_ic` | -0.00715 |
| `main.nw_t10` | -1.34230 |
| `main.partial_ic` | -0.00352 |
| `main.partial_t` | -1.15000 |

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

- **[c1]**（置信度：`low`）隔夜跳空与同日日内收益的负向协同（耦合）强度刻画知情交易者与流动性提供者的短期博弈；耦合越强，隔夜信息被日内反向修正越充分，未来五日价格沿日内修正方向延续的概率越高，且该效应独立于传统五日反转与换手率。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，五日持有期，2023-01至2025-12评估窗口 · 边界限制：该假设在本次检验中未获支持：主项与残差IC方向为负且不显著，故仅作为待检验命题保留，不能视为已证实机制。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且未达显著性门槛，NW t(10) 亦为负且绝对值低于常规阈值；分期看两个子区间方向一致为负但均不显著，说明该耦合信号在样本内未呈现预期的正向五日预测力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：全样本与2023-2024、2025两个子区间 · 边界限制：仅反映秩相关预测力，不直接等同于可交易收益；样本为单一指数成分池，外推需谨慎。
- **[c3]**（置信度：`high`）在控制传统短期反转、换手率等变量后，部分控制残差IC与完整控制残差IC均为负，且对应t值未达显著水平；完整控制残差t值接近但未越过负向显著边界，表明主项信号在剥离传统因子后未产生正向增量信息。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号对传统五日反转与换手率等控制变量的增量检验 · 边界限制：残差IC为负仅说明未获正向增量，不能据此断言该耦合与未来收益存在稳定负向关系。
- **[c4]**（置信度：`high`）回测层面，零成本、1倍与2倍交易成本下的超额收益均为负，年化收益与信息比率亦为负；同时组合换手率与隐含换手率处于较高水平，换手负担明显侵蚀了本已为负的信号表现。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.turnover`、`main.implied_turnover` · 适用范围：双周调仓、76次再平衡的真实成本回测 · 边界限制：回测结果受调仓频率与成本假设影响；负超额不能单独归因于成本，零成本下已为负说明信号本身缺乏多头超额。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证实验（对耦合取相反符号构造的对照信号）的平均IC为正但未达显著，其语义裁决为unknown，未满足预设的负向方向预期；这提示主项负IC可能部分源于符号构造与对照方向设定，而非稳健的独立经济机制，需与主项结果并列解读而非互相替代。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10` · 适用范围：反证语义方向检验，独立于历史七项门禁参考 · 边界限制：反证语义裁决为unknown，方向证据不充分；不能据此确认或排除任何单一机制。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与对照信号与低换手率因子呈正相关，按符号约定指向更低的原始换手暴露；同时与波动率、滚动贝塔等风险因子存在一定相关，且日度秩自相关较高，说明信号排序稳定性强但可能承载风格暴露，独立预测价值的归因存在混杂。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.daily_rank_autocorr`、`main.corr_ret5` · 适用范围：主项信号与常见风格/流动性因子的横截面相关结构 · 边界限制：相关性为线性/秩相关度量，不能完全刻画非线性暴露；因子相关不等于因果混杂。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长历史窗口与不同指数池上重估该耦合信号，并采用分层组合、行业中性化与更严格的因子正交化，检验其是否在剔除风格暴露后仍具增量预测力，同时评估更低换手表达（如延长平滑窗口）能否改善成本后表现。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_2x` · 适用范围：样本外与跨池稳健性检验设计 · 边界限制：属于研究设计建议，尚未执行，结论待验证。
