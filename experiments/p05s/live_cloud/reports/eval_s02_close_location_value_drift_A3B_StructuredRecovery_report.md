# 收盘价在当日高低区间的相对位置（CLV）中期偏移（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股收盘价在当日最高价与最低价区间内的相对位置（Close Location Value = (2*close - high - low)/(high - low) 的中期均值或变化），是否反映尾盘资金承接或出货压力并对未来五日收益具有独立预测价值？请设计方向或竞争反证并检验换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(rolling_std(ret(hfq_close, 1), 20) <= rolling_mean(rolling_std(ret(hfq_close, 1), 20), 60), -rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 60), 0))`
- **反证表达式**：`rank(-rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 60 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.79% |
| `bt.beta` | 1.10940 |
| `bt.excess_0x` | 1.03% |
| `bt.excess_1x` | -2.23% |
| `bt.excess_2x` | -5.39% |
| `bt.ir` | -0.12180 |
| `bt.sharpe` | 0.26350 |
| `bt.turnover` | 12.68190 |
| `challenge.causal_high_vol_ic` | 0.02234 |
| `challenge.causal_low_vol_ic` | -0.01194 |
| `challenge.corr_log_float_mv` | -0.15350 |
| `challenge.corr_low_turn60` | -0.20890 |
| `challenge.corr_mom_230_20` | -0.17000 |
| `challenge.corr_ret5` | -0.14320 |
| `challenge.corr_rolling_beta60` | 0.32780 |
| `challenge.corr_vol10` | 0.13540 |
| `challenge.coverage` | 0.98040 |
| `challenge.daily_rank_autocorr` | 0.98660 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 3.21000 |
| `challenge.mean_ic` | -0.00348 |
| `challenge.nw_t10` | -0.25470 |
| `main.causal_high_vol_ic` | 0.00616 |
| `main.causal_low_vol_ic` | -0.00370 |
| `main.corr_log_float_mv` | -0.07700 |
| `main.corr_low_turn60` | -0.13750 |
| `main.corr_mom_230_20` | -0.04360 |
| `main.corr_ret5` | -0.12320 |
| `main.corr_rolling_beta60` | 0.19080 |
| `main.corr_vol10` | -0.08430 |
| `main.coverage` | 0.98040 |
| `main.daily_rank_autocorr` | 0.88770 |
| `main.days` | 704.00000 |
| `main.full_ctrl_t10` | -1.13800 |
| `main.full_ic` | -0.00671 |
| `main.implied_turnover` | 12.13000 |
| `main.mean_ic` | -0.00140 |
| `main.nw_t10` | -0.13590 |
| `main.partial_ic` | 0.00179 |
| `main.partial_t` | 0.31000 |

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

- **[c1]**（置信度：`low`）CLV 中期均值越高（收盘越贴近当日最高）可能反映尾盘拉高但缺乏真实承接，因而对未来五日收益具有负向预测；取负号后构成正向反转信号，且该效应在低波动状态下更稳定、在高波状态下被趋势与波动风格淹没。
  - 依据：`main.mean_ic`、`main.causal_low_vol_ic`、`main.causal_high_vol_ic` · 适用范围：动态中证500成分股，2023-01至2025-12评估窗口 · 边界限制：该假设为待检验命题，主项与分状态证据均未提供支持性显著性。

### 条件性前提与机制设想

- **[c6]**（置信度：`medium`）程序化门禁裁决为 rejects，历史七项门禁均未通过；主项覆盖率与日度秩自相关显示信号在时间上高度持续，换手可能主要来自排名缓慢漂移而非高频翻转，因此成本敏感性结论对调仓与成本设定较为敏感。上述换手来源判断仅为基于持续性诊断的条件性推断，残差与相关性比较不足以确立唯一驱动因素或归因份额。
  - 依据：`main.coverage`、`main.daily_rank_autocorr`、`main.days`、`bt.turnover` · 适用范围：门禁与信号持续性诊断 · 边界限制：门禁裁决为程序自动生成，本论断仅复述其结果，不替代独立统计推断；换手来源与成本敏感性的解释存在不确定性，未做归因分解。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且不显著，NW t(10) 为负；分期看 2023-2024 为负、2025 转正，方向不一致。加入部分控制后残差 IC 转正但 t 值很小，加入完整控制后残差 IC 与 t 值均为负，未达到任何正向门禁阈值。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，全样本与分期 · 边界限制：残差 IC 符号在部分控制与完整控制之间翻转，说明控制变量集合对结论敏感。
- **[c3]**（置信度：`high`）成本与换手检验显示：零成本下超额为正，但 1x 与 2x 成本下超额均为负；组合换手与隐含换手均处于较高水平，换手负担足以吞掉零成本超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项回测，76 次调仓 · 边界限制：换手与成本结论依赖给定的成本假设与调仓频率设定。
- **[c5]**（置信度：`medium`）状态分层显示高波状态下的条件 IC 为正、低波状态下的条件 IC 为负，与“低波更稳定、高波被淹没”的设定方向相反；主项与波动率、滚动贝塔、动量及短期收益的相关均非零，说明信号与常见风格因子存在暴露。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_mom_230_20`、`main.corr_ret5` · 适用范围：主项条件 IC 与风格相关诊断 · 边界限制：条件 IC 未附显著性检验，分层样本量差异可能影响可比性。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义（direction，预期为正）下观测到的平均秩相关与 NW t 值均为负，语义裁决为 unknown，未构成对主项方向的有效反向确认；同时主项与低换手代理的相关为负，指向信号暴露于更高原始换手，与换手负担解释一致，而非独立于换手的承接/出货机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：反证方向检验与换手相关诊断 · 边界限制：反证语义裁决为 unknown，不能据此断言方向被证伪或证实；相关性仅为横截面暴露描述。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更细的日内尾盘成交与委托流数据上直接检验承接/出货机制，并在控制换手与波动分层后重新评估条件 IC 的符号稳定性，以区分反转效应与换手暴露的竞争解释。
  - 依据：`main.corr_low_turn60`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：机制识别与条件效应复核 · 边界限制：当前数据仅含价格字段，无法直接观测尾盘资金流。
