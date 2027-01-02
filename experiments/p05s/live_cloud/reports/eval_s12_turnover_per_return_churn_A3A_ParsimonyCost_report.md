# 高换手滞涨摩擦（单位绝对收益所消耗的换手率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期累计换手率与绝对价格变动幅度之比（衡量单位价格波动消耗了多少筹码换手，识别高换手滞涨派发 vs 低换手轻松推动），在控制静态换手率与波动率暴露后，是否对未来五日超额收益具有独立预测价值？请设计竞争反证并严格检验费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-safe_div(rolling_sum(turn, 60), emax(rolling_mean(abs(ret(hfq_close, 60)), 20), 0.05)))`
- **反证表达式**：`rank(-safe_div(rolling_sum(turn, 60), emax(rolling_mean(abs(ret(hfq_close, 60)), 20), 0.05)))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 80 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 12.00% |
| `bt.beta` | 1.07620 |
| `bt.excess_0x` | 4.77% |
| `bt.excess_1x` | 2.54% |
| `bt.excess_2x` | 0.35% |
| `bt.ir` | 0.42520 |
| `bt.sharpe` | 0.49770 |
| `bt.turnover` | 8.30520 |
| `challenge.causal_high_vol_ic` | -0.02026 |
| `challenge.causal_low_vol_ic` | 0.03682 |
| `challenge.corr_log_float_mv` | 0.10890 |
| `challenge.corr_low_turn60` | 0.60150 |
| `challenge.corr_mom_230_20` | -0.04220 |
| `challenge.corr_ret5` | 0.01550 |
| `challenge.corr_rolling_beta60` | -0.19500 |
| `challenge.corr_vol10` | -0.09020 |
| `challenge.coverage` | 0.99350 |
| `challenge.daily_rank_autocorr` | 0.99800 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.87000 |
| `challenge.mean_ic` | 0.02273 |
| `challenge.nw_t10` | 2.26060 |
| `main.causal_high_vol_ic` | -0.01172 |
| `main.causal_low_vol_ic` | 0.02592 |
| `main.corr_log_float_mv` | 0.11500 |
| `main.corr_low_turn60` | 0.41200 |
| `main.corr_mom_230_20` | -0.00350 |
| `main.corr_ret5` | 0.01160 |
| `main.corr_rolling_beta60` | -0.04750 |
| `main.corr_vol10` | -0.00570 |
| `main.coverage` | 0.99350 |
| `main.daily_rank_autocorr` | 0.99710 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.54200 |
| `main.full_ic` | 0.00735 |
| `main.implied_turnover` | 3.57000 |
| `main.mean_ic` | 0.01663 |
| `main.nw_t10` | 3.09300 |
| `main.partial_ic` | 0.01368 |
| `main.partial_t` | 2.86300 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）中期累计换手率与绝对价格变动幅度之比刻画单位价格波动所消耗的筹码换手：高换手滞涨（派发）与低换手轻松推动（吸筹）之间存在横截面差异；在行业中性化剔除行业换手与波动率共同暴露后，该比值对未来 5 日超额收益具有独立正向预测价值（比值越低、即低换手推动型股票未来 5 日超额收益越高），且简化平滑结构可在换手可控（<=14x）下保留费后正超额。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，5日持有期 · 边界限制：该假设的独立预测部分未被完整控制残差检验通过，需降级为待验证假设。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且 NW t(10) 显著；部分控制残差 IC 为正且 t 值达到显著水平；但完整控制残差 IC 虽为正，其 NW t(10) 未达到显著阈值，因此完整控制下的独立预测价值未获统计支持。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，全样本评估窗口 · 边界限制：完整控制残差显著性不足，不能声称在控制静态换手率与波动率后仍具独立预测力。
- **[c3]**（置信度：`high`）回测在 1x 与 2x 交易成本下超额收益均为正，但 2x 成本下超额幅度明显收窄；组合换手水平较高，隐含换手与换手负担构成费后收益的主要侵蚀来源。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项组合回测，76次再平衡 · 边界限制：2x 成本下超额接近盈亏平衡，成本假设敏感性高。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义检验（incremental 目的、预期正向）观测到显著为正的平均秩相关与 NW t 值，但其独立语义裁决为 unknown；同时主项与低换手率暴露呈正相关，提示信号可能部分承载静态低换手/低波动风格暴露而非纯粹的筹码消耗机制，需与静态换手率及波动率解释竞争。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`challenge.corr_low_turn60`、`main.corr_vol10` · 适用范围：反证项与主项的相关结构对照 · 边界限制：反证语义裁决为 unknown，不能据此确认增量机制；相关性为正指向与更低原始换手暴露同向。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为 rejects：完整控制残差显著性门禁未通过，且 2025 子期主项与反证项的 IC 与 t 值均明显弱于 2023-2024 子期，信号稳定性存在时间衰减风险。
  - 依据：`main.full_ctrl_t10`、`main.mean_ic`、`challenge.mean_ic` · 适用范围：全样本与分期稳定性 · 边界限制：分期样本量不均衡，2025 子期天数较少，衰减判断需更长样本确认。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应在完整控制框架下重新检验残差 IC 的显著性，并对信号做换手率与波动率正交化处理，同时评估降低换手负担的平滑方案在 2x 成本下的费后稳健性。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_2x`、`bt.turnover` · 适用范围：后续验证设计 · 边界限制：需避免在已观测窗口内过拟合平滑参数。
