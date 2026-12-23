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

- **[c1]**（置信度：`low`）隔夜跳空与同日日内收益的负向耦合强度（隔夜涨则日内回吐、隔夜跌则日内修复）越强，未来五日价格越可能延续日内修正方向，且该效应独立于传统五日反转与换手率。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，五日持有期 · 边界限制：该假设为待检验命题，后续实证事实显示主项方向与假设相反且不显著。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且不显著，NW t(10)为负且未达显著阈值；分期方向一致为负。部分控制残差IC为负且t为负不显著；完整控制残差IC为负且t为负不显著。1x与2x交易成本下超额均为负，换手负担高。程序化裁决为rejects，历史七项门禁均未通过，不能声称全部通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项信号在sealed_holdout窗口的统计与回测表现 · 边界限制：主项IC方向与假设预期相反；回测超额为负且换手负担高，不支持低换手表达。

### 竞争解释与反证分析

- **[c3]**（置信度：`medium`）反证实验（方向相反构造）的观测平均IC为正但NW t(10)不显著，反证语义裁决为unknown，未达到预期负向显著；因此不能据此确认主项效应由特定机制驱动，也不能排除主项负IC源于与假设相反的符号设定或噪声。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：反证实验方向语义与主项对照 · 边界限制：反证语义裁决为unknown，方向证据不足，无法形成强竞争性解释的定论。

### 研究局限与风险边界

- **[c4]**（置信度：`high`）主项与换手率、波动率、滚动贝塔等存在相关性，且换手负担高；主项IC绝对值小、显著性不足，回测超额在真实双周成本下为负，样本仅覆盖有限窗口，结论外推受限。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.days`、`main.coverage`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项信号的相关性结构、成本敏感性与样本覆盖 · 边界限制：相关性为全样本统计，未做因果识别；换手与成本负担可能掩盖潜在弱信号。

### 下一步可证伪检验建议

- **[c5]**（置信度：`medium`）后续可在更严格的分期稳健性、换手约束与成本模型下，检验隔夜-日内耦合的符号设定与条件分组（高波动/低波动）差异，并复核反证实验的方向显著性。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.daily_rank_autocorr` · 适用范围：后续验证设计 · 边界限制：当前证据不足以支持该假设进入实盘或作为独立因子使用。
