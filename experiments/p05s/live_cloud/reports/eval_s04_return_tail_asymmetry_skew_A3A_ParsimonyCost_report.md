# 中期日收益率上行极值与下行极值的不对称偏度（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内最大单日涨幅与最大单日跌幅（或正收益幅度与负收益幅度均值）的不对称性（彩票型右偏偏好代理），在剥离传统短期反转与波动率风格后，是否对未来五日超额收益具有可交易的预测价值？请设计明确金融语义的反证并评估换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_max(ret(hfq_close, 1), 20) + rolling_min(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 20)))`
- **反证表达式**：`rank(rolling_max(ret(hfq_close, 1), 20) - rolling_min(ret(hfq_close, 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.43% |
| `bt.beta` | 1.01070 |
| `bt.excess_0x` | -4.84% |
| `bt.excess_1x` | -8.85% |
| `bt.excess_2x` | -12.68% |
| `bt.ir` | -1.10820 |
| `bt.sharpe` | -0.01880 |
| `bt.turnover` | 16.58440 |
| `challenge.causal_high_vol_ic` | -0.01530 |
| `challenge.causal_low_vol_ic` | -0.07365 |
| `challenge.corr_log_float_mv` | 0.06970 |
| `challenge.corr_low_turn60` | -0.51140 |
| `challenge.corr_mom_230_20` | 0.09670 |
| `challenge.corr_ret5` | 0.00310 |
| `challenge.corr_rolling_beta60` | 0.48940 |
| `challenge.corr_vol10` | 0.80430 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.96850 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 7.19000 |
| `challenge.mean_ic` | -0.05924 |
| `challenge.nw_t10` | -3.74500 |
| `main.causal_high_vol_ic` | -0.06520 |
| `main.causal_low_vol_ic` | -0.00669 |
| `main.corr_log_float_mv` | 0.08930 |
| `main.corr_low_turn60` | -0.05550 |
| `main.corr_mom_230_20` | -0.02690 |
| `main.corr_ret5` | 0.23680 |
| `main.corr_rolling_beta60` | 0.05550 |
| `main.corr_vol10` | 0.21550 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.91560 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.64500 |
| `main.full_ic` | -0.00650 |
| `main.implied_turnover` | 15.72000 |
| `main.mean_ic` | -0.02114 |
| `main.nw_t10` | -2.76950 |
| `main.partial_ic` | -0.01776 |
| `main.partial_t` | -3.41000 |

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

- **[c1]**（置信度：`medium`）在中证500动态成分股中，过去20个交易日最大单日涨幅相对最大单日跌幅的不对称性（右偏彩票代理）越高，未来5日超额收益越低；该负向关系在剥离短期反转与波动率后仍显著。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：中证500动态成分股，2023-01-09至2025-12-23样本外评估窗口 · 边界限制：该假设在完整控制后未获统计支持，仅部分控制残差呈负向显著，需区分“方向存在”与“可交易增量”两个层次。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且NW t(10)显著为负，分期方向一致为负；部分控制残差IC为负且t显著为负，但完整控制残差IC为负且t未达显著阈值，说明剥离短期反转与波动率后负向关系明显衰减。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在全样本及分期窗口的秩相关与残差回归结果 · 边界限制：完整控制残差t值未达2.0，不能声称在全部风格剥离后仍显著；分期2025年t值亦未达显著。
- **[c3]**（置信度：`high`）主项组合在0x、1x、2x交易成本下超额收益均为负，且随成本上升进一步恶化；换手水平较高，隐含换手与实现换手均处于高位，成本负担显著。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项多空组合回测，76次调仓，2023-01-16至2025-12-22执行窗口 · 边界限制：回测基于动态成分股与既定成本假设，未考虑冲击成本的非线性与容量约束。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义为负向对照（预期零效应），但观测到显著负向平均IC与显著负向NW t值，语义裁决为alert；这表明主项负向关系可能部分源于与高波动、低换手等风格暴露的共变，而非纯粹的右偏彩票定价机制，反证未呈现预期零效应。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`challenge.corr_rolling_beta60` · 适用范围：反证信号（最大涨幅减最大跌幅）与主项信号的对照 · 边界限制：反证与主项共享同一收益窗口，二者高度相关，反证显著为负不能单独证明主项机制，也不能排除共同风格驱动。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与短期反转、波动率存在明显相关性，且反证与波动率、滚动贝塔高度相关、与低换手负相关（指向更高原始换手），说明信号携带显著风格与换手负担；完整控制后显著性消失，程序化门禁裁决为rejects，不能声称全部门禁通过。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`challenge.corr_rolling_beta60`、`main.full_ctrl_t10` · 适用范围：信号相关结构与门禁裁决 · 边界限制：相关性为全样本秩相关，未做时变分解；门禁裁决基于既定阈值，阈值选择本身可能影响结论。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应在更严格的中性化框架下（同时控制短期反转、波动率、贝塔与流动性）检验残差IC的稳定性，并采用换手惩罚与容量约束评估净超额，同时构造与主项正交的纯右偏代理以分离彩票机制与波动率机制。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`main.implied_turnover` · 适用范围：后续研究设计建议 · 边界限制：建议依赖当前样本外窗口的结论，跨市场与跨周期外推需重新验证。
