# 收盘价在当日高低区间的相对位置（CLV）中期偏移（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股收盘价在当日最高价与最低价区间内的相对位置（Close Location Value = (2*close - high - low)/(high - low) 的中期均值或变化），是否反映尾盘资金承接或出货压力并对未来五日收益具有独立预测价值？请设计方向或竞争反证并检验换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-safe_div(rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 40), rolling_std(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 120)))`
- **反证表达式**：`rank(-safe_div(delta(rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 5), 5), rolling_std(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 120)))`
- **回看窗口 / 最小截面 / 成员口径**：主 120 / 反证 120 / 联合 120 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 10.22% |
| `bt.beta` | 1.20130 |
| `bt.excess_0x` | 3.90% |
| `bt.excess_1x` | 0.91% |
| `bt.excess_2x` | -2.00% |
| `bt.ir` | 0.21250 |
| `bt.sharpe` | 0.36730 |
| `bt.turnover` | 11.23530 |
| `challenge.causal_high_vol_ic` | 0.02439 |
| `challenge.causal_low_vol_ic` | -0.01705 |
| `challenge.corr_log_float_mv` | 0.00350 |
| `challenge.corr_low_turn60` | -0.00470 |
| `challenge.corr_mom_230_20` | 0.00180 |
| `challenge.corr_ret5` | -0.43100 |
| `challenge.corr_rolling_beta60` | -0.00300 |
| `challenge.corr_vol10` | 0.02670 |
| `challenge.coverage` | 0.96240 |
| `challenge.daily_rank_autocorr` | 0.67670 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.40000 |
| `challenge.mean_ic` | -0.00682 |
| `challenge.nw_t10` | -0.82320 |
| `main.causal_high_vol_ic` | 0.02567 |
| `main.causal_low_vol_ic` | -0.01012 |
| `main.corr_log_float_mv` | -0.12520 |
| `main.corr_low_turn60` | -0.17800 |
| `main.corr_mom_230_20` | -0.10720 |
| `main.corr_ret5` | -0.18320 |
| `main.corr_rolling_beta60` | 0.26460 |
| `main.corr_vol10` | 0.09770 |
| `main.coverage` | 0.96240 |
| `main.daily_rank_autocorr` | 0.97750 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.14800 |
| `main.full_ic` | -0.00098 |
| `main.implied_turnover` | 5.32000 |
| `main.mean_ic` | -0.00128 |
| `main.nw_t10` | -0.10300 |
| `main.partial_ic` | -0.00025 |
| `main.partial_t` | -0.04000 |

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

- **[c1]**（置信度：`medium`）CLV 中期均值相对自身长期波动的负向标准化（主项）反映尾盘承接不足后的均值回复；若该机制稳健，拉长平滑窗口应降低换手并保持正向预测，而短期变化版本应弱于中期水平版本。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：动态中证500成分股，未来五日收益预测 · 边界限制：该假设在本次样本中未获方向性支持，主项与短期变化版本的平均秩相关均为负且不显著。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且不显著（NW t(10) 亦为负且不显著），未达到正向预测门槛；分期看 2023-2024 为负、2025 转正，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：动态中证500成分股，717个交易日 · 边界限制：仅反映样本内秩相关统计，不构成因果推断；分期方向不稳定提示结果对时段敏感。
- **[c3]**（置信度：`high`）在部分控制与完整控制下，主项残差 IC 均为负且 t 值接近零、远未达到显著性门槛，说明在控制常见风格与流动性变量后未观察到独立正向预测力。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，含部分控制与完整控制残差 · 边界限制：残差 IC 为负且不显著，不能据此断言存在反向可交易信号，仅说明无正向增量信息。
- **[c4]**（置信度：`high`）主项组合在零成本下超额为正，但计入 1x 成本后超额收窄，2x 成本下超额转为负；换手负担较高，隐含换手与回测换手均处于较高水平。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项多空组合回测，76次调仓 · 边界限制：成本敏感性表明该信号在现实交易成本下难以覆盖换手负担；换手指标为组合层面统计。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）短期变化版本（挑战项）作为稳健性反证，其平均秩相关为负且不显著，与主项预期方向相反；按反证语义其结论为不确定，不能视为对主项机制的正面支持。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_low_turn60` · 适用范围：短期 CLV 变化版本，717个交易日 · 边界限制：反证语义判定为 unknown，且挑战项与短期收益存在较强负相关，提示其可能主要捕捉短期反转而非尾盘承接机制。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与流动性、动量、波动及短期收益等风格变量存在不可忽略的相关性，且换手与隐含换手偏高，意味着信号暴露可能部分来自风格与交易摩擦而非独立信息。
  - 依据：`main.corr_log_float_mv`、`main.corr_mom_230_20`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_rolling_beta60` · 适用范围：主项因子暴露诊断 · 边界限制：相关性为横截面秩相关，不能直接等同于因果混杂；换手相关为负指向更高原始换手。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长历史窗口与不同市场状态下检验 CLV 平滑窗口的换手—预测权衡，并检验其与短期反转因子的增量关系，以区分尾盘承接机制与短期反转解释。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.coverage`、`challenge.coverage` · 适用范围：扩展样本与因子正交化检验 · 边界限制：当前样本仅覆盖有限年份，且主项日度秩自相关较高，可能限制独立信息的识别。
