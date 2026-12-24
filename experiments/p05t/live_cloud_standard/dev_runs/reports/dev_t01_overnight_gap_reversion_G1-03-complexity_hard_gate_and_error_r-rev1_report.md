# 隔夜跳空收益率反转检验（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股短期隔夜跳空收益率（open(t)/close(t-1)-1 的滚动均值）是否对未来五日超额收益具有独立预测能力？请控制传统风格并检验双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))`
- **反证表达式**：`rank(rolling_mean(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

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
| `challenge.causal_high_vol_ic` | -0.02849 |
| `challenge.causal_low_vol_ic` | 0.01701 |
| `challenge.corr_log_float_mv` | 0.04580 |
| `challenge.corr_low_turn60` | 0.12510 |
| `challenge.corr_mom_230_20` | 0.03880 |
| `challenge.corr_ret5` | 0.13140 |
| `challenge.corr_rolling_beta60` | 0.00810 |
| `challenge.corr_vol10` | 0.00540 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.94960 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 10.99000 |
| `challenge.mean_ic` | 0.00754 |
| `challenge.nw_t10` | 0.95780 |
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

- **[c1]**（置信度：`low`）个股隔夜跳空收益的20日滚动均值可能反映持续的隔夜流动性/信息不对称溢价，长窗平滑后信号更稳定、换手更低，行业中性化可剥离短期反转风格后保留独立预测力，从而在双周调仓下毛超额覆盖1x成本。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.turnover` · 适用范围：动态中证500成分股，2020-01-16至2022-12-21验证窗口，双周调仓 · 边界限制：该假设在本次程序化裁决中未被支持：主项IC与NW t未达门槛，1x/2x成本下超额为负，换手偏高。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项行业中性化20日隔夜跳空滚动均值的平均秩相关为main.mean_ic，NW t(10)为main.nw_t10，均未达到预设的IC与t值门槛；分期方向为正但2022年子期明显走弱。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号，验证窗口全样本 · 边界限制：仅反映秩相关统计，不构成因果或唯一机制证明；子期样本量不均衡。
- **[c3]**（置信度：`medium`）在控制传统风格后，主项完整控制残差IC为main.full_ic且t值为main.full_ctrl_t10，部分控制残差IC为main.partial_ic且t值为main.partial_t，残差预测力在统计上为正，但主项原始IC与成本后超额未同步通过。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号，完整/部分风格控制残差 · 边界限制：残差IC为正不能替代主项门槛与成本门槛；控制变量集合与共线性可能影响残差解释。
- **[c4]**（置信度：`high`）双周调仓回测中，0x、1x、2x成本下超额收益分别为bt.excess_0x、bt.excess_1x、bt.excess_2x，均为负；换手为bt.turnover，隐含换手为main.implied_turnover，年化收益bt.ann_return与IR bt.ir亦为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir` · 适用范围：双周调仓回测，验证窗口 · 边界限制：成本后超额为负，无法支持“毛超额覆盖1x成本”的假设；换手水平较高。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项信号与短期反转风格存在正相关（main.corr_ret5），且与低换手风格相关（main.corr_low_turn60）；反证对照的mean_ic与NW t均未达显著为正，语义裁决为unknown，因此不能排除信号主要被短期反转与风格暴露解释，而非独立的隔夜流动性溢价。
  - 依据：`main.corr_ret5`、`main.corr_low_turn60`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：主项与反证对照，验证窗口 · 边界限制：相关性与反证语义仅提供竞争性解释线索，不能单独证明或排除某一机制。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为rejects：主项IC与NW t门槛、1x/2x成本超额门槛及历史反证参考项均未通过，仅分期方向一致与部分/完整控制残差项通过；因此不能声称全部门禁通过或信号具备独立可交易预测力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：整体研究结论边界 · 边界限制：裁决基于验证窗口与给定成本假设；样本期与成分股动态范围有限。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同调仓频率下检验长窗平滑信号，并加入更严格的换手约束与成本敏感性分析，以区分短期反转暴露与隔夜流动性溢价的独立贡献。
  - 依据：`bt.turnover`、`main.implied_turnover`、`main.corr_ret5`、`main.full_ic` · 适用范围：未来研究设计 · 边界限制：属于研究建议，非本次证据结论。
