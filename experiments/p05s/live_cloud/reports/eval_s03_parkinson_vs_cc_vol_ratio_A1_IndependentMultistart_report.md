# 高低振幅波动与收盘对收盘波动率之比（日内噪声比）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股基于最高价/最低价振幅衡量的日内波动幅度（log(high/low) 滚动均值）与传统收盘对收盘收益率标准差之比，是否刻画了日内无方向噪声摩擦并对未来五日收益具有独立于静态波动率的预测能力？请设计竞争反证并检验双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`FORMULA_MISMATCH` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-spearman_corr(log(hfq_high) - log(hfq_low), abs(safe_div(hfq_close, hfq_open) - 1), 20) - corr(log(hfq_high) - log(hfq_low), rolling_std(ret(hfq_close, 1), 20), 20))`
- **反证表达式**：`cs_zscore(-corr(log(hfq_high) - log(hfq_low), abs(safe_div(hfq_close, hfq_open) - 1), 5) - corr(log(hfq_high) - log(hfq_low), turn, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 20 / 联合 40 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.77% |
| `bt.beta` | 0.95270 |
| `bt.excess_0x` | 2.06% |
| `bt.excess_1x` | -3.17% |
| `bt.excess_2x` | -8.13% |
| `bt.ir` | -0.48450 |
| `bt.sharpe` | 0.26920 |
| `bt.turnover` | 20.26560 |
| `challenge.causal_high_vol_ic` | 0.01281 |
| `challenge.causal_low_vol_ic` | 0.00712 |
| `challenge.corr_log_float_mv` | -0.02830 |
| `challenge.corr_low_turn60` | 0.05550 |
| `challenge.corr_mom_230_20` | 0.00050 |
| `challenge.corr_ret5` | -0.10560 |
| `challenge.corr_rolling_beta60` | -0.04470 |
| `challenge.corr_vol10` | -0.22380 |
| `challenge.coverage` | 0.99780 |
| `challenge.daily_rank_autocorr` | 0.73410 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 22.31000 |
| `challenge.mean_ic` | 0.00853 |
| `challenge.nw_t10` | 1.91280 |
| `main.causal_high_vol_ic` | 0.01553 |
| `main.causal_low_vol_ic` | 0.01087 |
| `main.corr_log_float_mv` | -0.01570 |
| `main.corr_low_turn60` | 0.03380 |
| `main.corr_mom_230_20` | 0.00780 |
| `main.corr_ret5` | -0.05350 |
| `main.corr_rolling_beta60` | -0.03940 |
| `main.corr_vol10` | -0.17390 |
| `main.coverage` | 0.99780 |
| `main.daily_rank_autocorr` | 0.90690 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.37400 |
| `main.full_ic` | 0.00137 |
| `main.implied_turnover` | 20.41000 |
| `main.mean_ic` | 0.01202 |
| `main.nw_t10` | 2.13890 |
| `main.partial_ic` | 0.00869 |
| `main.partial_t` | 2.21700 |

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

- **[c1]**（置信度：`medium`）个股日内振幅（log(high/low)）与日内收益波动（close/open-1 滚动标准差）的滚动秩相关越低，代表价格波动中无方向噪声摩擦占比越高；在动态中证500成分股中，这类摩擦应被短期流动性提供者补偿，从而在未来5个交易日获得更高收益，且该效应独立于静态波动率与换手率。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：动态中证500成分股，未来5日收益预测，主项信号定义 · 边界限制：该假设的机制解释依赖噪声摩擦与流动性补偿的隐含假设，未直接观测流动性提供者行为；且主项公式与挑战项公式存在口径差异，需在统一口径下复核。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正且NW t(10)达到显著水平，分期方向一致为正；在部分控制残差下IC仍为正且t值显著，但在完整控制残差下IC大幅衰减且t值不显著，说明主项预测能力在加入完整控制变量后未能保持独立显著性。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，全样本与分期，部分控制与完整控制残差 · 边界限制：完整控制残差IC与t值均未达显著门槛，不能据此声称信号独立于静态波动率与换手率；分期中2023-2024子期t值不显著，显著性主要由2025子期贡献。
- **[c3]**（置信度：`high`）主项信号在零成本下超额为正，但在1x与2x交易成本下超额均转为负值，且组合换手负担较高，表明双周调仓的交易成本足以吞噬该信号的毛超额收益。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：双周调仓回测，1x与2x成本情景 · 边界限制：成本假设为线性比例成本，未考虑冲击成本的非线性与容量约束；换手负担高意味着实盘可实现性进一步受限。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（以日内振幅与换手率滚动相关构造的竞争信号）的平均秩相关为正但NW t(10)未达显著门槛，其反证语义裁决为unknown；同时主项与静态波动率呈负相关、与低换手呈正相关，提示主项预测力可能部分反映低波动/低换手风格暴露而非独立的噪声摩擦补偿机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_low_turn60`、`challenge.corr_vol10`、`challenge.corr_low_turn60` · 适用范围：竞争反证与风格暴露对照 · 边界限制：反证语义裁决为unknown，不能据此确认或排除竞争解释；相关性为横截面秩相关，未做因果识别。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为rejects，完整控制残差显著性与双周成本下超额两项未通过，且主项与挑战项公式口径不一致（主项使用振幅对日内收益波动相关，挑战项使用振幅对换手率相关），因此不能声称全部检验通过，结论仅适用于当前样本窗口与成本设定。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.coverage`、`main.days` · 适用范围：门禁裁决与公式口径一致性 · 边界限制：样本覆盖与天数有限，2025子期主导显著性，外推至其他市场状态需谨慎。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应在统一公式口径下重跑主项与反证项，并补充对流动性提供者补偿机制的直接检验（如做市/流动性因子暴露、订单流不平衡代理变量），同时在非线性冲击成本与容量约束下评估双周调仓的可实现超额。
  - 依据：`main.corr_rolling_beta60`、`main.corr_log_float_mv`、`main.corr_mom_230_20`、`main.corr_ret5`、`main.daily_rank_autocorr` · 适用范围：机制识别与成本可实现性验证 · 边界限制：当前证据仅支持相关性层面的风格暴露刻画，机制检验需新增数据字段。
