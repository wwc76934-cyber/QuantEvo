# 中期日收益率上行极值与下行极值的不对称偏度（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内最大单日涨幅与最大单日跌幅（或正收益幅度与负收益幅度均值）的不对称性（彩票型右偏偏好代理），在剥离传统短期反转与波动率风格后，是否对未来五日超额收益具有可交易的预测价值？请设计明确金融语义的反证并评估换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_mean(positive(ret(hfq_close, 1)), 20) - rolling_mean(negative(ret(hfq_close, 1)), 20), rolling_std(ret(hfq_close, 1), 20)))`
- **反证表达式**：`rank(spearman_corr(rolling_mean(positive(ret(hfq_close, 1)), 60) - rolling_mean(negative(ret(hfq_close, 1)), 60), ret(hfq_close, 5), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 120 / 联合 120 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.90% |
| `bt.beta` | 0.86630 |
| `bt.excess_0x` | -0.77% |
| `bt.excess_1x` | -4.88% |
| `bt.excess_2x` | -8.82% |
| `bt.ir` | -0.62150 |
| `bt.sharpe` | 0.19320 |
| `bt.turnover` | 16.28460 |
| `challenge.causal_high_vol_ic` | -0.02248 |
| `challenge.causal_low_vol_ic` | -0.00074 |
| `challenge.corr_log_float_mv` | 0.00450 |
| `challenge.corr_low_turn60` | 0.04450 |
| `challenge.corr_mom_230_20` | -0.05380 |
| `challenge.corr_ret5` | 0.02010 |
| `challenge.corr_rolling_beta60` | -0.01250 |
| `challenge.corr_vol10` | 0.02460 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.98910 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 8.61000 |
| `challenge.mean_ic` | -0.00611 |
| `challenge.nw_t10` | -0.88450 |
| `main.causal_high_vol_ic` | -0.04606 |
| `main.causal_low_vol_ic` | 0.00260 |
| `main.corr_log_float_mv` | 0.14980 |
| `main.corr_low_turn60` | 0.00050 |
| `main.corr_mom_230_20` | 0.01830 |
| `main.corr_ret5` | 0.35640 |
| `main.corr_rolling_beta60` | -0.03050 |
| `main.corr_vol10` | 0.15440 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.92990 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.18800 |
| `main.full_ic` | -0.00131 |
| `main.implied_turnover` | 13.95000 |
| `main.mean_ic` | -0.00941 |
| `main.nw_t10` | -0.99970 |
| `main.partial_ic` | -0.01205 |
| `main.partial_t` | -1.49200 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，以正收益幅度均值相对负收益幅度均值的不对称性作为彩票型右偏代理，在剥离短期反转与波动率风格后，应对未来五日超额收益具有负向预测能力，且平滑窗口可降低换手。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口 · 边界限制：该假设为待检验命题，后续实证事实将对其支持程度进行裁决。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且未达到正向显著性门槛，NW t(10) 同样为负且不显著；在部分控制与完整控制短期反转和波动率后，残差 IC 仍为负且不显著，说明剥离传统风格后不存在可交易的正向预测价值。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号全样本及控制残差检验 · 边界限制：主项方向与假设预期相反，且分期方向不一致，不能据此断言存在稳定的负向可交易信号。
- **[c3]**（置信度：`high`）回测在零成本、1x 与 2x 交易成本下的超额收益均为负，换手水平较高，成本负担进一步恶化表现；程序化门禁裁决为拒绝，历史七项门禁均未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：回测边界内76次调仓的样本外表现 · 边界限制：换手与成本结论依赖当前调仓频率与成本假设，未覆盖其他平滑参数设定。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义检验（增量性、预期负向）观测到的平均秩相关与 NW t 均为负但不显著，语义裁决为未知；主项与反证在分期上方向不一致（2023-2024 主项为正、2025 主项为负），提示观测到的弱负向关系可能由样本期波动或风格暴露驱动，而非稳定的彩票型右偏定价机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv` · 适用范围：反证语义检验与主项风格相关性对照 · 边界限制：反证语义裁决为 unknown，不能作为独立机制确认或否定的充分证据。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与短期反转及波动率存在明显相关性，且换手负担高、日度秩自相关偏低，表明信号在剥离传统风格后信息含量有限；此外反证语义裁决为未知、历史门禁全部未通过，结论受样本期与参数设定限制。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.daily_rank_autocorr`、`main.implied_turnover`、`challenge.corr_low_turn60` · 适用范围：信号构造与样本外检验的整体局限 · 边界限制：未系统扫描平滑窗口与持有期组合，无法排除其他参数下存在弱信号的可能。
