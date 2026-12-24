# 当前收盘价距离中期阶段高点的相对接近度（高点锚定）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当前收盘价与其过去中期（如 60 至 120 个交易日）最高收盘价的比值（投资者高点锚定效应代理），在剥离传统动量与短期反转风格后，是否仍对未来五日超额收益具有独立预测能力？请设计距低点接近度等反证并评估双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(hfq_close, rolling_max(hfq_close, 120)))`
- **反证表达式**：`rank(safe_div(delta(hfq_close, 120), rolling_max(hfq_close, 120) - rolling_min(hfq_close, 120)))`
- **回看窗口 / 最小截面 / 成员口径**：主 120 / 反证 121 / 联合 121 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 7.59% |
| `bt.beta` | 0.78860 |
| `bt.excess_0x` | 2.28% |
| `bt.excess_1x` | -1.50% |
| `bt.excess_2x` | -5.14% |
| `bt.ir` | -0.15580 |
| `bt.sharpe` | 0.38010 |
| `bt.turnover` | 14.42300 |
| `challenge.causal_high_vol_ic` | -0.03141 |
| `challenge.causal_low_vol_ic` | -0.00087 |
| `challenge.corr_log_float_mv` | 0.36240 |
| `challenge.corr_low_turn60` | -0.10140 |
| `challenge.corr_mom_230_20` | 0.48440 |
| `challenge.corr_ret5` | 0.20880 |
| `challenge.corr_rolling_beta60` | -0.05020 |
| `challenge.corr_vol10` | 0.19710 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.97690 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 4.28000 |
| `challenge.mean_ic` | -0.00841 |
| `challenge.nw_t10` | -0.57430 |
| `main.causal_high_vol_ic` | -0.06227 |
| `main.causal_low_vol_ic` | 0.02255 |
| `main.corr_log_float_mv` | 0.23530 |
| `main.corr_low_turn60` | 0.26300 |
| `main.corr_mom_230_20` | 0.22220 |
| `main.corr_ret5` | 0.31760 |
| `main.corr_rolling_beta60` | -0.35060 |
| `main.corr_vol10` | -0.13080 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.97620 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.05100 |
| `main.full_ic` | 0.00929 |
| `main.implied_turnover` | 4.45000 |
| `main.mean_ic` | 0.00161 |
| `main.nw_t10` | 0.09740 |
| `main.partial_ic` | 0.00541 |
| `main.partial_t` | 0.58400 |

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

- **[c1]**（置信度：`low`）投资者以过去约半年（120 个交易日）最高收盘价为心理锚点，当前收盘价越接近该高点，锚定效应下卖压越弱、上行阻力越小，未来五日超额收益越高；该效应在剥离中期动量与短期反转后仍具独立预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口，五日持有期 · 边界限制：该假设在本样本中未获统计支持，仅作为待检验命题保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（当前收盘价/过去120日最高收盘价）的平均秩相关 IC 接近于零且 Newey-West t(10) 远低于常规显著性门槛，分期方向不一致：2023-2024 子期为正，2025 子期为负且绝对值更大，整体不满足主项 IC 与显著性门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与分期 · 边界限制：分期结果来自同一 sealed holdout 窗口，子期样本量不均衡（2025 仅约三分之一天数）。
- **[c3]**（置信度：`high`）在控制传统风格后，主项的部分控制残差 IC 与完整控制残差 IC 虽为正，但对应 t 值均未达到显著性门槛，说明剥离中期动量与短期反转后不存在可确认的独立预测力；程序化门禁裁决为 rejects，七项历史门禁均未通过。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项残差化检验 · 边界限制：残差 IC 点估计为正但置信区间跨零，不能据此推断存在弱效应。
- **[c4]**（置信度：`high`）回测层面，主项在零成本下超额为正，但在 1x 与 2x 双周交易成本下超额均转为负，且换手水平高、隐含换手显著，成本负担吞噬了全部名义超额；组合 IR 为负、Sharpe 为正但 beta 明显小于 1。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe`、`bt.beta` · 适用范围：双周调仓回测，76 次再平衡 · 边界限制：成本假设为线性比例模型，未刻画冲击成本与容量约束。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（距低点接近度）按方向语义预期为正，但观测到的平均秩相关为负且 t 值不显著，语义裁决为 unknown；同时主项与短期反转、中期动量及低换手代理存在明显秩相关，提示主项信号可能主要承载反转/动量与换手结构的混合暴露，而非独立的锚定效应。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_low_turn60` · 适用范围：反证方向检验与风格相关性诊断 · 边界限制：反证语义裁决为 unknown，不能据此确认或排除锚定机制；相关性为秩相关，非因果分解。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与反证项的日度秩自相关均很高，信号变化缓慢，叠加高换手与双周调仓，使净超额对交易成本高度敏感；此外主项与低换手代理正相关（指向更低原始换手），与波动、规模等风格存在中等相关，样本仅覆盖单一指数成分与有限年份，结论外推受限。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.corr_low_turn60`、`main.corr_log_float_mv`、`main.corr_vol10`、`main.coverage` · 适用范围：样本与实现层面 · 边界限制：未做行业中性化与分市值分层检验，覆盖度接近满值但不代表流动性约束下的可交易性。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更宽股票池与更长历史上，对主项做行业与市值中性化后的残差 IC 检验，并引入非线性锚定形式（如距高点分位数分段）与换手惩罚版本，以区分锚定效应与反转/动量混合暴露。
  - 依据：`main.full_ic`、`main.partial_ic`、`challenge.mean_ic` · 适用范围：后续研究设计 · 边界限制：属于研究建议，未在本证据包中执行。
