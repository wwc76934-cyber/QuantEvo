# 隔夜跳空收益率反转检验（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股短期隔夜跳空收益率（open(t)/close(t-1)-1 的滚动均值）是否对未来五日超额收益具有独立预测能力？请控制传统风格并检验双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 20))`
- **反证表达式**：`neutral(rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 10))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 11 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -3.33% |
| `bt.beta` | 1.02620 |
| `bt.excess_0x` | -2.60% |
| `bt.excess_1x` | -6.72% |
| `bt.excess_2x` | -10.66% |
| `bt.ir` | -0.84050 |
| `bt.sharpe` | -0.14490 |
| `bt.turnover` | 14.45930 |
| `challenge.causal_high_vol_ic` | -0.01234 |
| `challenge.causal_low_vol_ic` | 0.01049 |
| `challenge.corr_log_float_mv` | 0.02920 |
| `challenge.corr_low_turn60` | 0.10360 |
| `challenge.corr_mom_230_20` | 0.02320 |
| `challenge.corr_ret5` | 0.13610 |
| `challenge.corr_rolling_beta60` | -0.00690 |
| `challenge.corr_vol10` | -0.02990 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.89630 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 22.19000 |
| `challenge.mean_ic` | 0.00574 |
| `challenge.nw_t10` | 1.13550 |
| `main.causal_high_vol_ic` | -0.01572 |
| `main.causal_low_vol_ic` | 0.01647 |
| `main.corr_log_float_mv` | 0.04720 |
| `main.corr_low_turn60` | 0.11470 |
| `main.corr_mom_230_20` | 0.03110 |
| `main.corr_ret5` | 0.10400 |
| `main.corr_rolling_beta60` | -0.00320 |
| `main.corr_vol10` | -0.01270 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.95120 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 2.17300 |
| `main.full_ic` | 0.00976 |
| `main.implied_turnover` | 11.24000 |
| `main.mean_ic` | 0.00977 |
| `main.nw_t10` | 1.80520 |
| `main.partial_ic` | 0.01038 |
| `main.partial_t` | 2.20100 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）个股隔夜跳空收益的20日滚动均值经行业中性化后，可能反映中期信息冲击或情绪漂移，并在剥离短期反转等传统风格共线暴露后对未来5日超额收益具有独立正向预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21，主项20日滚动均值信号 · 边界限制：该假设仅由残差IC与部分控制结果提供支持，主项IC与NW t值未达到预设门槛，且程序化裁决为rejects，不能视为已证实。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关IC为正但未达到预设门槛，其NW t(10)亦未达到预设门槛；完整控制残差IC为正且对应t值达到预设门槛，部分控制残差IC与t值同样为正且显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项20日滚动隔夜跳空均值，验证窗口全样本 · 边界限制：主项IC与NW t值未过门槛，历史7项门禁中前两项未通过，程序化裁决为rejects；残差显著不能替代主项显著性。
- **[c3]**（置信度：`high`）回测中主项在0x、1x与2x交易成本下的超额收益均为负，换手率高于14x，年化收益、IR与Sharpe均为负；因此毛超额无法覆盖1x交易成本，双周换手显著低于14x的假设不成立。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`main.implied_turnover` · 适用范围：主项信号双周调仓回测，验证窗口 · 边界限制：回测结果受样本区间与成本假设影响，但当前证据直接否定成本覆盖与低换手假设。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）主项与短期反转等传统风格存在正相关暴露，残差IC的显著性可能部分来自对传统风格暴露的剥离方式与行业中性化处理，而非隔夜跳空信号本身的独立信息；同时反证项的平均IC为正但NW t值未达显著，反证语义为unknown，不能据此确认稳健性。
  - 依据：`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_vol10`、`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5` · 适用范围：主项与反证项的风格相关结构及反证语义 · 边界限制：相关暴露与残差显著性并存，无法仅凭现有统计区分独立信息与风格剥离效应；反证语义为unknown，不构成正向确认。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项平均IC与NW t值未达预设门槛，1x与2x成本下超额为负，历史第7项对照参考未通过，程序化裁决为rejects；因此不能声称该信号已通过全部门禁或具备可交易的双周成本覆盖能力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：整体研究结论与门禁裁决 · 边界限制：结论受验证窗口、动态成分股与成本模型约束；子期IC方向一致为正但显著性不足，2022年子期NW t值更低。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）可在更长样本与不同滚动窗口下复核主项IC的稳定性，并采用更严格的风格中性化与换手约束，检验残差预测力是否在扣除交易成本后仍成立。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`main.days`、`challenge.days` · 适用范围：后续验证设计 · 边界限制：当前证据不足以支持该信号进入实盘或作为独立因子使用。
