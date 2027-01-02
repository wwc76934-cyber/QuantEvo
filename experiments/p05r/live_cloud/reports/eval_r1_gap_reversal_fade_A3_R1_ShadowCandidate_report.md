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

- **[c1]**（置信度：`low`）个股隔夜跳空与同日日内收益的负向协同强度（耦合越强代表隔夜信息被日内反向修正越充分）对未来五日收益具有正向预测价值，且该效应应独立于传统五日反转与换手率。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，五日预测期 · 边界限制：该假设在本样本中未获支持：主项IC为负且不显著，完整控制残差IC亦为负，故假设方向与实证方向相反。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且未达到显著性门槛，Newey-West t统计量亦为负且绝对值低于2；分期看2023-2024与2025两段主项IC均为负，方向一致但均不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号在评估窗口内的秩相关与显著性统计 · 边界限制：仅反映样本内统计，不能外推至其他市场状态或更长窗口。
- **[c3]**（置信度：`high`）在控制传统短期反转、换手率、规模、波动、动量与滚动贝塔等变量后，完整控制残差IC为负且t统计量接近但未越过负向显著门槛，部分控制残差IC亦为负且不显著，说明主项信号在剔除传统因子后未呈现正向增量预测力。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号对传统短期反转与换手率等控制变量的增量检验 · 边界限制：残差IC为负不等于证明存在稳定反向alpha，需结合成本与换手进一步判断可交易性。
- **[c4]**（置信度：`high`）回测在零成本、1倍与2倍交易成本下超额收益均为负，且随成本上升而恶化；组合换手率处于较高水平，隐含换手亦高，交易成本负担显著。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：双周调仓回测，76次再平衡，真实成本情景 · 边界限制：回测结果受样本期与成分股动态调整影响，换手率口径为组合层面近似。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证实验采用与主项相反的符号构造，其语义预期为负向；但观测到的反证平均IC为正且t统计量未达显著，语义裁决为unknown，因此不能据此确认主项方向被稳健反证，也不能排除主项负IC主要源于构造符号与换手/反转暴露的混杂。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_low_turn60` · 适用范围：反证语义方向检验与主项因子暴露相关性 · 边界限制：反证语义裁决为unknown，方向证据不充分；相关性仅刻画线性暴露，不能完全分离机制。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与低换手60日相关性为正，指向主项更偏向低换手暴露；同时主项与波动率、滚动贝塔等存在相关性，且高波动与低波动分组IC均为负，说明信号表现可能受波动状态与换手结构混杂，独立预测价值的识别受限。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：因子暴露结构与波动分组条件表现 · 边界限制：相关性为全样本线性度量，分组IC未做多重检验校正，机制归因需更严格的条件实验。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可检验将耦合信号与换手率、短期反转做正交化后的残差组合，并在不同波动状态与不同调仓频率下评估净成本后表现，以区分信号本身与换手/波动暴露的贡献。
  - 依据：`main.full_ic`、`main.partial_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续验证设计 · 边界限制：属于研究建议，尚未在本次评估中执行。
