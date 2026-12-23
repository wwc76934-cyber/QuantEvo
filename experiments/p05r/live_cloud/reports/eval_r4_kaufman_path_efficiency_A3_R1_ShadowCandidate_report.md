# 多日价格净位移与累计路径总长度之比（趋势效率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内的收盘价净涨跌幅与逐日绝对涨跌幅累计和之比（Kaufman 多日路径效率，区分流畅单边趋势与剧烈来回拉锯），是否具有独立于短期反转与动量的五日预测价值？请结合路径方向（上涨效率 vs 下跌效率）设计反证实验并检验费后收益。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(delta(hfq_close, 120), rolling_sum(abs(delta(hfq_close, 1)), 120)))`
- **反证表达式**：`neutral(safe_div(delta(hfq_close, 120), rolling_sum(abs(delta(hfq_close, 1)), 120)) * sign(delta(hfq_close, 120)))`
- **回看窗口 / 最小截面 / 成员口径**：主 121 / 反证 121 / 联合 121 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.98% |
| `bt.beta` | 0.88040 |
| `bt.excess_0x` | -2.88% |
| `bt.excess_1x` | -4.80% |
| `bt.excess_2x` | -6.69% |
| `bt.ir` | -0.52710 |
| `bt.sharpe` | 0.19000 |
| `bt.turnover` | 7.75730 |
| `challenge.causal_high_vol_ic` | -0.01666 |
| `challenge.causal_low_vol_ic` | -0.01875 |
| `challenge.corr_log_float_mv` | 0.01990 |
| `challenge.corr_low_turn60` | -0.08520 |
| `challenge.corr_mom_230_20` | -0.01500 |
| `challenge.corr_ret5` | 0.01240 |
| `challenge.corr_rolling_beta60` | 0.08530 |
| `challenge.corr_vol10` | 0.13360 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.95550 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 7.61000 |
| `challenge.mean_ic` | -0.01824 |
| `challenge.nw_t10` | -2.78300 |
| `main.causal_high_vol_ic` | -0.02290 |
| `main.causal_low_vol_ic` | 0.00601 |
| `main.corr_log_float_mv` | 0.34970 |
| `main.corr_low_turn60` | -0.06220 |
| `main.corr_mom_230_20` | 0.45440 |
| `main.corr_ret5` | 0.15050 |
| `main.corr_rolling_beta60` | -0.09050 |
| `main.corr_vol10` | 0.15300 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.98610 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.82600 |
| `main.full_ic` | 0.00689 |
| `main.implied_turnover` | 3.00000 |
| `main.mean_ic` | -0.00113 |
| `main.nw_t10` | -0.09790 |
| `main.partial_ic` | -0.00624 |
| `main.partial_t` | -0.75900 |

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

- **[c1]**（置信度：`high`）若路径效率的负向预测价值主要来自短窗口噪声与短期反转/波动风格重叠，则延长至120日并做行业中性化后，信号与corr_ret5的相关性应进一步下降、换手降至8x以下；若长窗口效率比仍为负IC且毛超额为负，则说明该路径效率构造在探索集上不具备独立于反转与动量的费后价值。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.corr_ret5`、`bt.turnover`、`bt.excess_0x` · 适用范围：动态中证500成分股，120日路径效率主项构造，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设以探索集为检验对象，结论外推至其他指数或更长窗口需重新验证。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项路径效率的平均秩相关IC为负但绝对值很小，Newey-West t统计量接近零，未达到正向显著性门槛；分期看2023-2024年IC为正且不显著，2025年IC转负且显著，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项120日路径效率，全样本与分期 · 边界限制：分期样本量不均，2025年天数较少，分期显著性受样本长度影响。
- **[c3]**（置信度：`high`）在加入完整控制变量后，主项残差IC转为正值但幅度有限，其t统计量未达到显著性门槛；部分控制残差IC为负且不显著，说明控制短期反转、动量与波动风格后主项不存在稳健的独立预测力。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项路径效率，完整控制与部分控制残差 · 边界限制：控制变量集固定，未覆盖全部潜在风格因子。
- **[c4]**（置信度：`high`）主项组合在零成本、1x与2x交易成本下的超额收益均为负，且随成本上升进一步恶化；换手率处于中等水平，隐含换手与实现换手接近，成本负担并非超额为负的唯一来源。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项路径效率多空组合，费后收益 · 边界限制：回测边界为物理截断至2025-12-31，执行日与信号日间隔已按purge_gap处理。

### 竞争解释与反证分析

- **[c5]**（置信度：`high`）反证实验将路径效率乘以路径方向符号，其平均IC为负且Newey-West t统计量显著为负，与反证语义预期方向一致；但该反证语义独立于传统七项正向门禁，不能据此声称主项通过全部门禁。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_low_turn60` · 适用范围：方向反证实验，挑战项构造 · 边界限制：反证语义仅检验方向一致性，不替代主项的正向显著性裁决；挑战项与主项共享120日窗口，独立性有限。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）主项与短期反转、动量及波动风格存在一定相关性，且与低换手因子的相关性为负，指向更高原始换手；日度秩自相关较高，信号持续性较强但预测方向不稳定，程序化裁决为拒绝，不能声称全部门禁通过。
  - 依据：`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_vol10`、`main.corr_low_turn60`、`main.daily_rank_autocorr` · 适用范围：主项风格暴露与信号持续性 · 边界限制：相关性为全样本统计，未做时变分解；低换手相关为负仅指向更高原始换手，不直接等同于成本劣势。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更短窗口与更长窗口之间做路径效率的窗口敏感性扫描，并在行业中性化基础上叠加市值与波动中性化，检验残差IC是否能在独立样本上稳定转正且通过成本门槛。
  - 依据：`main.full_ic`、`main.partial_ic`、`bt.excess_2x`、`challenge.corr_vol10` · 适用范围：路径效率构造的窗口与中性化改进方向 · 边界限制：属于探索性建议，尚未在密封留出集上验证。
