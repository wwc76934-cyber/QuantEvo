# 开盘后向上冲高幅度与向下探底幅度的不对称比（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股盘中相对开盘价的最大向上冲高幅度 (high/open - 1) 与最大向下探底幅度 (1 - low/open) 之间的中期不对称差值，是否反映了盘中买盘/卖盘主动冲击的持续失衡并对未来五日收益具备独立预测力？请设计反证并检验双周换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(hfq_high / hfq_open - 1, 20) - rolling_mean(1 - hfq_low / hfq_open, 20), rolling_mean(hfq_high / hfq_low - 1, 20)))`
- **反证表达式**：`rank(rolling_mean(hfq_high / hfq_low - 1, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.76% |
| `bt.beta` | 1.05110 |
| `bt.excess_0x` | -5.30% |
| `bt.excess_1x` | -9.15% |
| `bt.excess_2x` | -12.83% |
| `bt.ir` | -0.78270 |
| `bt.sharpe` | -0.03030 |
| `bt.turnover` | 15.97100 |
| `challenge.causal_high_vol_ic` | -0.01953 |
| `challenge.causal_low_vol_ic` | -0.08509 |
| `challenge.corr_log_float_mv` | 0.09000 |
| `challenge.corr_low_turn60` | -0.56160 |
| `challenge.corr_mom_230_20` | 0.14470 |
| `challenge.corr_ret5` | -0.01650 |
| `challenge.corr_rolling_beta60` | 0.49280 |
| `challenge.corr_vol10` | 0.78740 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.99520 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.45000 |
| `challenge.mean_ic` | -0.06890 |
| `challenge.nw_t10` | -3.73340 |
| `main.causal_high_vol_ic` | -0.06856 |
| `main.causal_low_vol_ic` | -0.01377 |
| `main.corr_log_float_mv` | 0.16530 |
| `main.corr_low_turn60` | -0.18070 |
| `main.corr_mom_230_20` | 0.04710 |
| `main.corr_ret5` | 0.32950 |
| `main.corr_rolling_beta60` | 0.10170 |
| `main.corr_vol10` | 0.28640 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.94600 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.18700 |
| `main.full_ic` | -0.00107 |
| `main.implied_turnover` | 12.05000 |
| `main.mean_ic` | -0.02730 |
| `main.nw_t10` | -2.55020 |
| `main.partial_ic` | -0.01609 |
| `main.partial_t` | -2.43200 |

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

- **[c1]**（置信度：`medium`）个股盘中相对开盘价的最大向上冲高幅度与最大向下探底幅度的中期不对称差值，反映买盘/卖盘主动冲击的持续失衡；若买盘冲击持续占优，则信息未完全反映，未来5日收益更高，故该不对称差值对未来5日收益有正向独立预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，20日回看窗口，未来5日收益预测 · 边界限制：该假设在本次封存留出样本中未获支持，方向与预期相反，且独立预测力在完整控制后消失。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且统计显著（NW t(10) 显著为负），两个子期方向均为负；加入部分控制后残差 IC 仍为负且显著，但完整控制残差 IC 接近零且不显著，说明主项原始负向预测力在控制变量后基本被吸收。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：封存留出样本全窗口及2023-2024、2025子期 · 边界限制：主项 IC 为负，与假设的正向预测方向相反；完整控制残差 IC 不显著，不能声称存在独立预测力。
- **[c3]**（置信度：`high`）回测层面，主项在0x、1x、2x交易成本下的超额收益均为负，年化收益与信息比率亦为负；换手负担较高，隐含换手显著高于反证项，成本上升进一步扩大负超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.turnover`、`main.implied_turnover` · 适用范围：2023-01至2025-12回测窗口，76次调仓 · 边界限制：回测超额为负且换手高，双周换手成本下不具备可交易性；程序化门禁裁决为 rejects。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（仅以高低价振幅构造的对照因子）的平均秩相关为负且 NW t(10) 显著为负，反证语义裁决为 opposed，即观测方向与预期的正向竞争关系相反；这提示主项的不对称差值可能主要承载波动/振幅类信息而非买盘冲击持续占优的信息，且主项与波动率、短期收益存在明显相关，竞争性解释不能被排除。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_ret5`、`challenge.corr_vol10` · 适用范围：反证语义对照与相关性诊断 · 边界限制：反证语义仅用于竞争性解释，不替代历史七门禁的参考项；相关性为横截面秩相关，不能单独确立因果机制。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与低换手率指标呈负相关，指向更高原始换手；同时主项日度秩自相关较高，信号持续性较强但换手负担与成本敏感度仍构成约束；此外完整控制残差 IC 不显著，独立预测力证据不足。
  - 依据：`main.corr_low_turn60`、`main.daily_rank_autocorr`、`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover` · 适用范围：换手与信号持续性诊断 · 边界限制：相关方向仅描述统计关联，不构成因果；换手负担与成本敏感性限制了策略可行性。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更严格的中性化与行业/规模分层框架下，检验不对称差值在剔除振幅与短期反转成分后的增量信息，并采用更贴近实际的双周调仓成本假设复核其可交易性。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续研究设计建议 · 边界限制：当前样本与门禁结果不支持该因子直接上线，后续检验需重新设定假设与成本参数。
