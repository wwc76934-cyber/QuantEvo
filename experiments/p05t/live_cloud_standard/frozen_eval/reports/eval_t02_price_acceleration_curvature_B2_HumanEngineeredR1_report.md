# 中期价格收益二阶加速度（近期收益减前期收益）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期收盘收益率（如近10日）相对前一段滞后同长度收盘收益率的二阶加速度变化，在剥离一阶传统动量与短期反转暴露后，是否具有独立的未来五日预测价值？请设计一阶动量反证并检验换手与费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(delta(ret(hfq_close, 20), 20), 20))`
- **反证表达式**：`rank(delta(ret(hfq_close, 20), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 41 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.12% |
| `bt.beta` | 1.06190 |
| `bt.excess_0x` | -2.57% |
| `bt.excess_1x` | -6.51% |
| `bt.excess_2x` | -10.29% |
| `bt.ir` | -0.71860 |
| `bt.sharpe` | 0.08740 |
| `bt.turnover` | 15.94030 |
| `challenge.causal_high_vol_ic` | -0.04013 |
| `challenge.causal_low_vol_ic` | -0.00358 |
| `challenge.corr_log_float_mv` | 0.01850 |
| `challenge.corr_low_turn60` | 0.00280 |
| `challenge.corr_mom_230_20` | -0.15790 |
| `challenge.corr_ret5` | 0.30620 |
| `challenge.corr_rolling_beta60` | 0.01920 |
| `challenge.corr_vol10` | 0.09990 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.90570 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 19.40000 |
| `challenge.mean_ic` | -0.01261 |
| `challenge.nw_t10` | -1.15040 |
| `main.causal_high_vol_ic` | -0.02102 |
| `main.causal_low_vol_ic` | -0.00319 |
| `main.corr_log_float_mv` | 0.01120 |
| `main.corr_low_turn60` | -0.00400 |
| `main.corr_mom_230_20` | -0.09450 |
| `main.corr_ret5` | 0.04750 |
| `main.corr_rolling_beta60` | 0.01550 |
| `main.corr_vol10` | 0.07160 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.98950 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.40300 |
| `main.full_ic` | -0.00260 |
| `main.implied_turnover` | 14.48000 |
| `main.mean_ic` | -0.00759 |
| `main.nw_t10` | -0.93310 |
| `main.partial_ic` | -0.00302 |
| `main.partial_t` | -0.47300 |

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

- **[c1]**（置信度：`medium`）若二阶加速度信号（20日收益差再平滑）的独立预测信息来自中期动量曲率而非日度噪声，则延长平滑窗应降低换手并压缩成本拖累，同时完整控制残差 IC 保持显著负向；若残差 IC 随平滑窗延长衰减至不显著，则应判定信号主要由短窗抖动驱动并放弃。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设为事前设定，本证据包仅提供单一平滑窗（20日）与单一反证构造，未包含多平滑窗扫描结果，无法直接验证窗长单调性。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且数值很小，Newey-West t 统计量绝对值低于常规显著性阈值，未达到正向预测门禁要求。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：主项表达式 neutral(rolling_mean(delta(ret(hfq_close,20),20),20))，全样本717个交易日 · 边界限制：仅反映秩相关均值与自相关调整后t值，不构成对任何因果机制的推断。
- **[c3]**（置信度：`high`）在剥离一阶动量与短期反转等暴露后，主项的部分控制残差 IC 与完整控制残差 IC 均为负向且 t 统计量不显著，说明独立于传统动量/反转的增量预测信息在统计上不可确认。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，控制变量含动量、反转、波动、规模等暴露 · 边界限制：残差IC为负向不显著，不能据此断言存在反向可交易信号；控制集覆盖范围有限。
- **[c4]**（置信度：`high`）主项策略在零成本、1x成本与2x成本下的超额收益均为负，换手率处于较高水平，且隐含换手与实测换手均高于事前设定的换手目标，费后表现未通过成本门禁。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项多空/多头组合回测，76次调仓，2023-01-16至2025-12-22执行 · 边界限制：回测边界已做物理截断与purge处理，但成本假设为线性比例模型，未刻画冲击成本非线性。
- **[c6]**（置信度：`high`）主项信号在2023-2024子期与2025子期的平均秩相关方向不一致，分期方向一致性门禁未通过；程序化裁决为 rejects，历史七项门禁均未通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项分期稳定性检验 · 边界限制：子期样本长度不等（480天 vs 237天），2025子期统计功效较低。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证构造（未平滑的 rank(delta(ret,20),20)）的平均秩相关为负且不显著，其与短期反转暴露的相关性明显高于主项，提示主项与反证之间的差异更多体现为平滑对短期反转暴露的稀释，而非独立于一阶动量的曲率信息；反证语义裁决为 unknown，不能作为正向增量证据。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`main.corr_ret5`、`challenge.corr_mom_230_20`、`main.corr_mom_230_20` · 适用范围：主项与反证表达式在相同评估窗口的对照 · 边界限制：反证语义为 unknown，仅能说明方向与显著性未达预期，不能排除其他未观测混杂因素。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）本证据包仅覆盖单一平滑窗与单一反证构造，缺少平滑窗从短到长的系统扫描、行业中性化敏感性以及换手约束下的组合优化检验，因此无法对“中期动量曲率”假设给出最终取舍结论。
  - 依据：`main.coverage`、`main.days`、`main.daily_rank_autocorr` · 适用范围：研究设计层面 · 边界限制：覆盖率为高但窗长维度未展开，日度秩自相关较高提示信号持续性可能被高估。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）后续应执行平滑窗（5/10/20/40日）网格扫描，并在每个窗长下同时报告完整控制残差 IC、换手与1x/2x费后超额，以检验换手下降与残差显著性是否可同时满足。
  - 依据：`main.full_ic`、`bt.turnover`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：假设检验的后续验证路径 · 边界限制：需在独立样本外区间执行以避免选择偏差。
