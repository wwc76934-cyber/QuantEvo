# 当前收盘价距离中期阶段高点的相对接近度（高点锚定）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当前收盘价与其过去中期（如 60 至 120 个交易日）最高收盘价的比值（投资者高点锚定效应代理），在剥离传统动量与短期反转风格后，是否仍对未来五日超额收益具有独立预测能力？请设计距低点接近度等反证并评估双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(safe_div(hfq_close, rolling_max(hfq_close, 252)), rolling_std(ret(hfq_close, 1), 20)))`
- **反证表达式**：`neutral(safe_div(safe_div(hfq_close, rolling_min(hfq_close, 252)), rolling_std(ret(hfq_close, 1), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 252 / 反证 252 / 联合 252 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 7.90% |
| `bt.beta` | 0.64370 |
| `bt.excess_0x` | 1.51% |
| `bt.excess_1x` | -1.21% |
| `bt.excess_2x` | -3.86% |
| `bt.ir` | -0.20860 |
| `bt.sharpe` | 0.50090 |
| `bt.turnover` | 10.48700 |
| `challenge.causal_high_vol_ic` | 0.02174 |
| `challenge.causal_low_vol_ic` | 0.05132 |
| `challenge.corr_log_float_mv` | 0.13750 |
| `challenge.corr_low_turn60` | 0.26440 |
| `challenge.corr_mom_230_20` | 0.21260 |
| `challenge.corr_ret5` | 0.05390 |
| `challenge.corr_rolling_beta60` | -0.28500 |
| `challenge.corr_vol10` | -0.55760 |
| `challenge.coverage` | 0.99860 |
| `challenge.daily_rank_autocorr` | 0.96950 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 7.76000 |
| `challenge.mean_ic` | 0.04402 |
| `challenge.nw_t10` | 4.80410 |
| `main.causal_high_vol_ic` | 0.01384 |
| `main.causal_low_vol_ic` | 0.06525 |
| `main.corr_log_float_mv` | 0.07610 |
| `main.corr_low_turn60` | 0.38280 |
| `main.corr_mom_230_20` | 0.11370 |
| `main.corr_ret5` | 0.05760 |
| `main.corr_rolling_beta60` | -0.34910 |
| `main.corr_vol10` | -0.59590 |
| `main.coverage` | 0.99860 |
| `main.daily_rank_autocorr` | 0.98090 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 3.52100 |
| `main.full_ic` | 0.02218 |
| `main.implied_turnover` | 4.99000 |
| `main.mean_ic` | 0.05255 |
| `main.nw_t10` | 4.85400 |
| `main.partial_ic` | 0.04809 |
| `main.partial_t` | 6.94000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）将个股当前收盘价与过去252日最高收盘价之比按20日收益波动率标准化后，剩余的高点接近度在剥离传统动量与短期反转后仍可能对未来五日超额收益具有独立预测力，且该预测力不应主要来自波动率风格暴露。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设仅针对标准化后的高点比值；若标准化未能有效剥离波动率，则剩余信号可能仍含波动率成分。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且统计显著，部分控制残差IC与完整控制残差IC均为正且显著，说明在控制传统动量、短期反转等风格后仍存在正向残差预测力；但分期看2025年子期IC明显弱于2023-2024年且未达显著，信号强度存在时间衰减。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本及分期 · 边界限制：全样本显著不代表各子期均稳健；2025年子期t值低于常规阈值，需警惕样本后期衰减。
- **[c3]**（置信度：`high`）主项与vol10呈显著负相关，与低换手代理corr_low_turn60为正，指向主项更偏向低原始换手股票；与滚动beta60亦呈负相关，与短期反转、动量及流通市值相关性较弱。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_rolling_beta60`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_log_float_mv` · 适用范围：主项横截面相关结构 · 边界限制：相关结构仅反映线性秩相关，不能排除非线性风格暴露；corr_low_turn60为正表示更低原始换手，而非更高换手。
- **[c4]**（置信度：`high`）回测在零成本下超额为正，但在1x与2x交易成本下超额均转为负，且换手水平较高，程序化裁决为rejects；因此不能声称全部门禁通过，成本后经济显著性不成立。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir` · 适用范围：双周调仓回测，含交易成本情景 · 边界限制：高换手使信号在现实成本下难以覆盖交易摩擦；零成本正超额不足以支持可交易性结论。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（距低点接近度）的平均IC与NW t值均显著为正，且其与vol10负相关更强、与低换手代理正相关更弱；按反证语义其方向与预期一致但语义裁决为unknown，提示主项的正向残差预测力可能部分来自与低点接近度共享的锚定/反转成分，而非高点锚定独有的独立信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：反证对照与竞争性解释 · 边界限制：反证语义裁决为unknown，不能据此断言主项机制被替代；仅表明存在需要进一步区分的共享成分。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与反证在高低波动分组中的因果IC均显示低波动组IC高于高波动组，说明信号表现受波动率分层影响；同时主项日度秩自相关较高、隐含换手不低，叠加成本后超额转负，构成对可交易性与独立性的双重限制。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.daily_rank_autocorr`、`main.implied_turnover`、`bt.turnover` · 适用范围：波动率分层与换手/成本限制 · 边界限制：分组IC差异提示波动率标准化可能未完全消除分层效应；高自相关与高换手并存需结合调仓频率进一步评估。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应检验对波动率进行更严格正交化或分层中性化后，高点比值残差IC是否仍显著为正，并在更低换手调仓频率与更现实成本假设下复核超额收益，以区分锚定效应与波动率/低点反转的共享成分。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic`、`bt.excess_1x` · 适用范围：后续验证设计 · 边界限制：属于研究建议，尚未在本次证据中执行。
