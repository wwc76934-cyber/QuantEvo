# 隔夜跳空后的日内回吐耦合强度（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股在发生隔夜跳空后当日日内收益朝相反方向回吐的耦合强度（即隔夜涨跌与同日日内修正的负向协同关系）是否具有独立于传统短期反转与换手率的五日预测价值？请自主设计可证伪假设、低换手表达、具有明确金融语义的反证实验，并检验真实双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5) - spearman_corr(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5), turn, 20))`
- **反证表达式**：`rank(rolling_mean(corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5) - spearman_corr(rolling_mean(corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5), turn, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 44 / 反证 44 / 联合 44 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -1.07% |
| `bt.beta` | 0.95230 |
| `bt.excess_0x` | -4.77% |
| `bt.excess_1x` | -9.43% |
| `bt.excess_2x` | -13.86% |
| `bt.ir` | -1.49870 |
| `bt.sharpe` | -0.04990 |
| `bt.turnover` | 19.24480 |
| `challenge.causal_high_vol_ic` | 0.01874 |
| `challenge.causal_low_vol_ic` | 0.00335 |
| `challenge.corr_log_float_mv` | -0.00790 |
| `challenge.corr_low_turn60` | -0.03840 |
| `challenge.corr_mom_230_20` | -0.02100 |
| `challenge.corr_ret5` | 0.00200 |
| `challenge.corr_rolling_beta60` | 0.04030 |
| `challenge.corr_vol10` | 0.05780 |
| `challenge.coverage` | 0.99780 |
| `challenge.daily_rank_autocorr` | 0.96960 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 17.26000 |
| `challenge.mean_ic` | 0.00715 |
| `challenge.nw_t10` | 1.34230 |
| `main.causal_high_vol_ic` | -0.01874 |
| `main.causal_low_vol_ic` | -0.00335 |
| `main.corr_log_float_mv` | 0.00790 |
| `main.corr_low_turn60` | 0.03840 |
| `main.corr_mom_230_20` | 0.02100 |
| `main.corr_ret5` | -0.00200 |
| `main.corr_rolling_beta60` | -0.04030 |
| `main.corr_vol10` | -0.05780 |
| `main.coverage` | 0.99780 |
| `main.daily_rank_autocorr` | 0.96960 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.93200 |
| `main.full_ic` | -0.00645 |
| `main.implied_turnover` | 17.26000 |
| `main.mean_ic` | -0.00715 |
| `main.nw_t10` | -1.34230 |
| `main.partial_ic` | -0.00352 |
| `main.partial_t` | -1.15000 |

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

- **[c1]**（置信度：`low`）隔夜跳空幅度与同日日内收益的负向协同（隔夜涨则日内回吐、隔夜跌则日内修复）强度越高，未来五日价格越可能延续日内修正方向，且该效应独立于传统五日反转与换手率。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.corr_ret5`、`main.corr_low_turn60` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，五日预测期 · 边界限制：该假设在本次样本中未获方向性支持，仅作为待检验命题保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且未达常规显著性阈值，NW t(10)亦为负且绝对值低于2；分期方向一致为负。加入完整控制后残差IC仍为负且t值未达显著，部分控制残差IC同样为负且不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号，全样本及2023-2024、2025两个子期 · 边界限制：子期方向一致为负，但均未达显著水平；不能据此断言效应稳定存在。
- **[c3]**（置信度：`high`）回测在零成本、1x与2x交易成本下超额收益均为负，年化收益为负、IR为负，且换手率与隐含换手率均处于较高水平，换手负担明显。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.turnover`、`main.implied_turnover` · 适用范围：双周调仓回测，76次再平衡，2023-01至2025-12 · 边界限制：成本敏感性显示负超额随成本上升而扩大，但零成本下已为负，说明问题不限于交易成本。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证实验采用方向相反的对照信号，其平均秩相关为正但t值低于2，语义裁决为unknown；该结果不能支持主项假设，也不能排除主项负向结果由与反转、换手率或波动率相关的共同暴露所驱动。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_vol10` · 适用范围：反证对照信号与主项的相关性结构 · 边界限制：反证语义裁决为unknown，方向性证据不足；相关性仅反映线性关联，不能确立因果。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与低换手60日相关性为正，指向更低原始换手；与10日波动率相关性为负，且高波动组与低波动组的因果IC符号相反，说明信号表现对波动状态敏感，存在状态依赖与样本外衰减风险。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.daily_rank_autocorr` · 适用范围：主项信号在波动分组与换手维度上的暴露 · 边界限制：高日度秩自相关表明信号变化缓慢，可能放大换手与容量约束。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续应在更长样本与不同市场状态下检验该耦合信号的符号稳定性，并构造换手约束更强的低换手表达与更严格的成本模型，以区分信号失效与表达/成本设计问题。
  - 依据：`main.days`、`main.coverage`、`bt.turnover`、`bt.excess_2x` · 适用范围：未来研究设计 · 边界限制：当前样本仅覆盖约三年、717个交易日，结论外推受限。
