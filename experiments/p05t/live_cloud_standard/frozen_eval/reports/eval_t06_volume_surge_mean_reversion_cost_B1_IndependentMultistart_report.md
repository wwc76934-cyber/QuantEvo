# 单日成交量变化率脉冲引发的换手成本侵蚀归因（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，基于成交股数变化（volume / rolling_mean(volume, 20) 或 delta(volume, 1)）构造的放量反转信号，请重点归因其在双周 0x 毛超额与 1x/2x 实盘成本之间的收益侵蚀结构，并检验中期平滑能否在保留预测方向的同时将换手率控制在可交易区间。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-ts_rank(rolling_mean(safe_div(delta(volume, 1), rolling_mean(volume, 20)), 20), 60))`
- **反证表达式**：`rank(-rolling_mean(safe_div(delta(volume, 1), rolling_mean(volume, 20)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 98 / 反证 39 / 联合 98 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.90% |
| `bt.beta` | 0.95560 |
| `bt.excess_0x` | -3.84% |
| `bt.excess_1x` | -9.27% |
| `bt.excess_2x` | -14.40% |
| `bt.ir` | -1.39090 |
| `bt.sharpe` | -0.04180 |
| `bt.turnover` | 22.36910 |
| `challenge.causal_high_vol_ic` | 0.04684 |
| `challenge.causal_low_vol_ic` | 0.01157 |
| `challenge.corr_log_float_mv` | -0.00440 |
| `challenge.corr_low_turn60` | -0.03590 |
| `challenge.corr_mom_230_20` | 0.08690 |
| `challenge.corr_ret5` | -0.21220 |
| `challenge.corr_rolling_beta60` | -0.00190 |
| `challenge.corr_vol10` | -0.21990 |
| `challenge.coverage` | 0.98960 |
| `challenge.daily_rank_autocorr` | 0.63200 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 21.19000 |
| `challenge.mean_ic` | 0.02028 |
| `challenge.nw_t10` | 2.56340 |
| `main.causal_high_vol_ic` | 0.03777 |
| `main.causal_low_vol_ic` | 0.00013 |
| `main.corr_log_float_mv` | 0.00040 |
| `main.corr_low_turn60` | -0.06510 |
| `main.corr_mom_230_20` | 0.07400 |
| `main.corr_ret5` | -0.20400 |
| `main.corr_rolling_beta60` | 0.00970 |
| `main.corr_vol10` | -0.14270 |
| `main.coverage` | 0.98960 |
| `main.daily_rank_autocorr` | 0.59430 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.71400 |
| `main.full_ic` | 0.00286 |
| `main.implied_turnover` | 21.22000 |
| `main.mean_ic` | 0.00942 |
| `main.nw_t10` | 1.23000 |
| `main.partial_ic` | 0.00970 |
| `main.partial_t` | 2.10500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）日度成交股数相对20日均量的突然放大反映短期流动性冲击与情绪过热，随后5日倾向反转；对日度放量变化率做20日滚动均值平滑并转换为60日时序分位，可在保留负向预测方向的同时降低换手，使信号落入可交易区间。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设在程序化门禁下被否决（verdict=rejects），主项IC、完整控制残差IC与成本后超额均未达门槛，平滑与分位转换未能使信号落入可交易区间。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号平均秩相关未达到主项IC门槛，NW t(10)未达到显著性门槛；分期方向一致为正，但2023-2024子期IC接近零且不显著，2025子期IC与t值明显更高。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号，全样本与分期子样本 · 边界限制：分期方向一致为正仅说明符号稳定，不能替代全样本显著性；2025子期表现更强可能受样本期结构影响。
- **[c3]**（置信度：`high`）加入完整控制变量后，主项残差IC未达到残差IC>0且t>=2的门槛；部分控制残差IC与t值达到部分控制门槛。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号，完整控制与部分控制残差检验 · 边界限制：部分控制通过而完整控制未通过，说明预测信息对控制变量集合敏感，不能据此断言信号具有独立于全部控制变量的增量预测力。
- **[c4]**（置信度：`high`）主项回测在0x、1x、2x成本下的超额均为负，且随成本上升进一步恶化；换手率处于极高水平，年化收益与IR亦为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir` · 适用范围：主项信号回测，2023-01-13至2025-12-22执行区间 · 边界限制：0x毛超额已为负，成本侵蚀结构并非唯一问题；高换手进一步放大成本拖累，但无法据此区分信号方向失效与成本侵蚀各自的贡献比例。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证对照信号的平均IC与NW t(10)均显著为正，语义判定为aligned，且其换手与主项同处极高水平；这提示主项表现不佳可能部分源于平滑与分位转换改变了信号结构，而非放量反转机制本身完全不存在。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.implied_turnover`、`main.implied_turnover`、`challenge.daily_rank_autocorr`、`main.daily_rank_autocorr` · 适用范围：主项与反证对照信号比较 · 边界限制：反证语义仅用于稳健性对照，不替代主项门禁裁决；反证信号换手同样极高，不能据此认为其具备可交易性。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与反证信号均与短期收益及波动率存在较强负相关，且与中期动量存在正相关；同时两者换手率均处于极高水平，表明信号可能主要承载短期反转与波动暴露，而非独立的放量信息。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_mom_230_20`、`challenge.corr_ret5`、`challenge.corr_vol10`、`challenge.corr_mom_230_20`、`bt.turnover` · 适用范围：主项与反证信号的相关性结构 · 边界限制：相关性不能确定因果归属；高换手与短期暴露叠加，使信号在实盘成本下难以保留预测收益。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应检验在保留放量反转方向的前提下，采用更长平滑窗口、换手约束或分位阈值调整能否在完整控制变量下恢复残差显著性，并在1x/2x成本下实现正超额。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`challenge.mean_ic` · 适用范围：信号改进与成本敏感性测试 · 边界限制：当前证据仅支持提出测试方向，不能预判改进后信号必然通过门禁；需避免在样本内过拟合平滑与阈值参数。
