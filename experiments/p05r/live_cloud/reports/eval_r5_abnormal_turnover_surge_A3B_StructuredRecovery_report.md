# 换手率相对自身中长期中枢的突发异动偏离（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期换手率相对自身长期常态中枢的异常放大（关注度突发冲击）或极度萎缩，在剥离静态低换手因子（low_turn60）与市值暴露后，是否仍对未来五日收益具有可交易的独立预测力？请设计区分“换手率静态水平”与“换手率突发异常”的反证，并严格评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-rolling_mean(log(safe_div(turn, rolling_mean(turn, 60))), 20))`
- **反证表达式**：`rank(-rolling_mean(log(safe_div(turn, rolling_mean(turn, 60))), 20) - rolling_mean(log(safe_div(turn, rolling_mean(turn, 60))), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 119 / 联合 119 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.09% |
| `bt.beta` | 1.03540 |
| `bt.excess_0x` | 1.80% |
| `bt.excess_1x` | -1.04% |
| `bt.excess_2x` | -3.81% |
| `bt.ir` | -0.04740 |
| `bt.sharpe` | 0.33520 |
| `bt.turnover` | 10.96050 |
| `challenge.causal_high_vol_ic` | 0.04687 |
| `challenge.causal_low_vol_ic` | 0.02568 |
| `challenge.corr_log_float_mv` | -0.04040 |
| `challenge.corr_low_turn60` | -0.00140 |
| `challenge.corr_mom_230_20` | 0.03110 |
| `challenge.corr_ret5` | -0.04240 |
| `challenge.corr_rolling_beta60` | 0.03210 |
| `challenge.corr_vol10` | -0.25790 |
| `challenge.coverage` | 0.98720 |
| `challenge.daily_rank_autocorr` | 0.99530 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.17000 |
| `challenge.mean_ic` | 0.03091 |
| `challenge.nw_t10` | 3.07800 |
| `main.causal_high_vol_ic` | 0.05051 |
| `main.causal_low_vol_ic` | 0.02240 |
| `main.corr_log_float_mv` | -0.02960 |
| `main.corr_low_turn60` | -0.06130 |
| `main.corr_mom_230_20` | 0.05510 |
| `main.corr_ret5` | -0.05310 |
| `main.corr_rolling_beta60` | 0.04320 |
| `main.corr_vol10` | -0.25070 |
| `main.coverage` | 0.98720 |
| `main.daily_rank_autocorr` | 0.99310 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.25300 |
| `main.full_ic` | 0.00128 |
| `main.implied_turnover` | 7.25000 |
| `main.mean_ic` | 0.02934 |
| `main.nw_t10` | 2.81190 |
| `main.partial_ic` | 0.01312 |
| `main.partial_t` | 2.39000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）个股换手率相对自身60日中枢的突发放大（关注度冲击）在剥离静态低换手水平与市值暴露后，对未来5日收益具有负向独立预测力；极度萎缩不构成同向信号。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口，5日预测期 · 边界限制：该假设的完整控制残差与成本后超额未获支持，需结合c2、c3的实证事实解读。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且NW t(10)显著，分期方向一致为正；加入部分控制后残差IC仍为正且显著，但加入完整控制后残差IC接近于零且不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在样本外窗口的横截面预测力与分层控制残差 · 边界限制：完整控制残差未通过显著性门槛，不能声称剥离全部静态暴露后仍具独立预测力。
- **[c3]**（置信度：`high`）回测在零成本下超额为正，但在1x与2x交易成本下超额均转为负；组合换手负担高，隐含换手与实现换手均处于较高水平，IR为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`main.implied_turnover` · 适用范围：主项策略在给定成本假设下的净超额与换手特征 · 边界限制：成本后超额为负，说明该信号在严格成本评估下不具可交易性；成本模型与执行假设的敏感性未在此展开。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（剔除自身长期中枢后的异常项）平均IC为正且NW t(10)显著，与假设预期的负向增量方向相反；反证语义裁决为unknown，不能作为支持主项独立增量的证据。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`challenge.corr_vol10` · 适用范围：反证构造与主项的增量对照语义 · 边界限制：反证语义裁决为unknown，且反证与主项的相关结构（如与波动、低换手暴露的相关）提示两者可能共享风险来源，需进一步分解。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与静态低换手暴露存在负相关，与波动暴露存在较强负相关，且日度秩自相关很高，表明信号可能部分承载静态低换手与低波动特征，且换手缓慢、调仓滞后。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.daily_rank_autocorr`、`main.corr_log_float_mv` · 适用范围：主项信号的暴露结构与稳定性 · 边界限制：相关性为线性秩相关，不能完全排除非线性或条件性独立成分；高自相关也可能放大成本负担。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应以完整控制残差为基准，检验异常换手项在控制静态低换手、市值、波动与动量后的增量IC，并在更细成本与执行假设下评估净超额，同时用反证项做方向性安慰剂检验。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：信号独立性与可交易性的后续验证设计 · 边界限制：当前样本外窗口仅覆盖有限年份与单一市场状态，结论外推需谨慎。
