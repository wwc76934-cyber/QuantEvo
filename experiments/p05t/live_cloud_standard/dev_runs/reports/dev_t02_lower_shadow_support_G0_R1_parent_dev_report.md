# 长下影线承接假设与反证检验（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股日内下影线相对实体或振幅的比例是否代表逢低买盘承接？请设计明确的上影线或纯振幅反证以检验其是否仅为短期反转代理。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, emax(hfq_high - hfq_low, 1e-12)), 20))`
- **反证表达式**：`neutral(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), emax(hfq_high - hfq_low, 1e-12)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.57% |
| `bt.beta` | 0.82530 |
| `bt.excess_0x` | 2.50% |
| `bt.excess_1x` | -1.99% |
| `bt.excess_2x` | -6.28% |
| `bt.ir` | -0.32960 |
| `bt.sharpe` | 0.08420 |
| `bt.turnover` | 14.94550 |
| `challenge.causal_high_vol_ic` | -0.00466 |
| `challenge.causal_low_vol_ic` | 0.00095 |
| `challenge.corr_log_float_mv` | 0.02150 |
| `challenge.corr_low_turn60` | -0.05590 |
| `challenge.corr_mom_230_20` | 0.00620 |
| `challenge.corr_ret5` | 0.02920 |
| `challenge.corr_rolling_beta60` | -0.00780 |
| `challenge.corr_vol10` | -0.02440 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.95050 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 11.47000 |
| `challenge.mean_ic` | -0.00022 |
| `challenge.nw_t10` | -0.05760 |
| `main.causal_high_vol_ic` | 0.01283 |
| `main.causal_low_vol_ic` | 0.01354 |
| `main.corr_log_float_mv` | 0.04420 |
| `main.corr_low_turn60` | 0.16130 |
| `main.corr_mom_230_20` | 0.06480 |
| `main.corr_ret5` | -0.02680 |
| `main.corr_rolling_beta60` | -0.12820 |
| `main.corr_vol10` | -0.19630 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.95110 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 0.37500 |
| `main.full_ic` | 0.00140 |
| `main.implied_turnover` | 11.10000 |
| `main.mean_ic` | 0.01339 |
| `main.nw_t10` | 2.83060 |
| `main.partial_ic` | 0.01215 |
| `main.partial_t` | 2.95100 |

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

- **[c1]**（置信度：`medium`）个股日内下影线占振幅比例经20日窗口平滑并行业中性化后，可能代表持续性逢低买盘承接强度，并对未来5日收益具有正向预测能力；若该预测在控制短期反转与波动风格后仍存在，则承接信息可能并非仅为短期反转或行业波动风格的代理。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：动态中证500成分股，2020-01-16至2022-12-21验证窗口，20日平滑、行业中性化、未来5日收益预测 · 边界限制：该论断为待检验假设，不能仅凭主项与部分控制结果确认其机制；完整控制残差与成本后超额未通过，且反证语义未给出支持性结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项下影线占振幅比例在验证窗口内的平均秩相关为正，NW t(10) 达到历史门禁阈值，且两个子期方向一致为正；但完整控制残差 IC 与 t 值未达到历史门禁要求。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.days` · 适用范围：主项信号在验证窗口的横截面预测表现与完整控制残差检验 · 边界限制：主项显著性不能替代完整控制后的增量检验；完整控制残差未通过，说明主项信息可能与其他风格或反转因子重叠。
- **[c3]**（置信度：`high`）主项策略在零成本情形下超额为正，但在1x与2x交易成本下超额均为负；策略换手较高，且隐含换手与回测换手均处于较高水平。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项策略在验证窗口的交易成本敏感性与换手特征 · 边界限制：成本后超额为负，表明该信号在给定换手与成本假设下不具备可交易性；结果依赖成本假设与再平衡频率。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）上影线占振幅比例作为方向相反的反证信号，其平均秩相关与 NW t 值均接近零且略偏负，反证语义裁决为未知；这不能支持“下影线信息仅为短期反转代理”的简单解释，但也未提供反向显著证据来排除其他竞争性解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.daily_rank_autocorr`、`challenge.implied_turnover` · 适用范围：上影线反证信号在验证窗口的预测表现与反证语义 · 边界限制：反证信号本身不显著，无法据此确认或否定下影线信号的机制；反证语义与历史门禁参考需分开解读。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与短期反转、低换手、波动率及滚动贝塔等风格存在相关性，且完整控制残差未通过门禁；因此不能把主项的正向预测解释为独立于反转与波动风格的纯承接信息。
  - 依据：`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号与常见风格因子的相关结构及增量信息检验 · 边界限制：相关性为线性或秩相关度量，不能完全刻画非线性重叠；完整控制残差未通过是主要约束。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在更严格的多因子正交化、分行业与分波动状态样本中检验下影线信号的增量预测，并设计纯振幅与上影线的联合反证及成本敏感度分析，以区分承接机制与短期反转代理。
  - 依据：`main.partial_ic`、`main.partial_t`、`challenge.mean_ic`、`challenge.nw_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续机制识别与稳健性检验设计 · 边界限制：当前验证窗口与反证信号不足以完成机制识别；未来检验需避免数据窥探并保持样本外验证。
