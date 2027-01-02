# 换手率自身的波动率与变异系数（筹码交易稳定性）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期换手率的标准差与均值之比（换手率变异系数，衡量交易活跃度是否平稳而非脉冲式游资炒作），在剥离静态低换手因子（low_turn60）与市值后，是否对未来五日收益具有独立可交易预测价值？请设计静态换手均值作为竞争对照并检验真实成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-safe_div(rolling_std(turn, 60), rolling_mean(turn, 60)))`
- **反证表达式**：`rank(-rolling_mean(turn, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.19% |
| `bt.beta` | 0.86310 |
| `bt.excess_0x` | -0.22% |
| `bt.excess_1x` | -2.79% |
| `bt.excess_2x` | -5.29% |
| `bt.ir` | -0.40550 |
| `bt.sharpe` | 0.31190 |
| `bt.turnover` | 10.09550 |
| `challenge.causal_high_vol_ic` | -0.02280 |
| `challenge.causal_low_vol_ic` | 0.06633 |
| `challenge.corr_log_float_mv` | 0.07820 |
| `challenge.corr_low_turn60` | 1.00000 |
| `challenge.corr_mom_230_20` | -0.09380 |
| `challenge.corr_ret5` | 0.03290 |
| `challenge.corr_rolling_beta60` | -0.52220 |
| `challenge.corr_vol10` | -0.48700 |
| `challenge.coverage` | 0.99370 |
| `challenge.daily_rank_autocorr` | 0.99970 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 0.34000 |
| `challenge.mean_ic` | 0.04432 |
| `challenge.nw_t10` | 2.48540 |
| `main.causal_high_vol_ic` | 0.01932 |
| `main.causal_low_vol_ic` | 0.02495 |
| `main.corr_log_float_mv` | 0.03250 |
| `main.corr_low_turn60` | 0.23960 |
| `main.corr_mom_230_20` | 0.02970 |
| `main.corr_ret5` | -0.02170 |
| `main.corr_rolling_beta60` | -0.15750 |
| `main.corr_vol10` | -0.17630 |
| `main.coverage` | 0.99370 |
| `main.daily_rank_autocorr` | 0.98780 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.10200 |
| `main.full_ic` | 0.00999 |
| `main.implied_turnover` | 4.93000 |
| `main.mean_ic` | 0.02356 |
| `main.nw_t10` | 2.60260 |
| `main.partial_ic` | 0.02106 |
| `main.partial_t` | 4.52100 |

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

- **[c1]**（置信度：`medium`）在中证500动态成分股中，中期换手率变异系数越低（交易活跃度越平稳、缺乏脉冲式游资炒作），未来五日收益越高；该二阶稳定性在剥离静态低换手水平与市值后仍具独立预测力，且优于单纯低换手均值的一阶解释。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic` · 适用范围：中证500动态成分股，2023-01至2025-12评估窗口，5日持有期 · 边界限制：该假设的独立预测力仅在统计层面得到部分支持，未通过真实成本下的可交易性检验。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（低换手率变异系数）平均秩相关为正且NW t(10)显著，分期方向一致为正；部分控制残差IC为正且t显著，完整控制残差IC为正且t显著，说明在剥离静态低换手与市值后仍保留正向残差信号。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号统计检验，全样本717个交易日 · 边界限制：残差IC为正仅表明统计关联，不构成因果机制证明；且统计显著未转化为成本后超额。
- **[c3]**（置信度：`high`）主项回测在1x与2x交易成本下超额均为负，且换手负担高（隐含换手显著高于对照），程序化门禁裁决为rejects，因此不能声称全部门禁通过或策略可交易。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir` · 适用范围：主项多空/多头组合回测，76次再平衡 · 边界限制：零成本超额亦为负，说明信号在组合层面未跑赢基准，成本并非唯一拖累。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）静态低换手均值对照（challenge）平均秩相关为正且NW t(10)显著，反证语义判定为aligned，表明一阶低换手水平本身即可解释相当部分收益预测；主项与静态低换手相关性为正但不高，二者并非同一信号，但对照的强表现构成对“二阶稳定性独立优于一阶”主张的竞争性解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：主项与静态低换手对照的竞争性比较 · 边界限制：对照在2025分期方向转负，稳定性弱于主项，但整体仍具显著预测力。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项隐含换手远高于静态低换手对照，且日度秩自相关低于对照，说明变异系数信号更易频繁翻转、交易成本敏感；同时主项与波动率、滚动beta存在负相关，可能部分承载低波动/低beta暴露而非纯粹的换手稳定性。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.corr_vol10`、`main.corr_rolling_beta60` · 适用范围：信号结构与暴露特征 · 边界限制：相关性为横截面秩相关，不能直接归因于风险因子暴露。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续需检验在降低换手（如延长持有期、信号平滑或设置换手缓冲）后主项能否在1x/2x成本下取得正超额，并检验对低波动与滚动beta中性化后残差信号是否仍显著。
  - 依据：`bt.excess_1x`、`bt.excess_2x`、`main.full_ic`、`main.corr_vol10` · 适用范围：信号改进与成本敏感性检验 · 边界限制：属于待验证方向，当前证据不支持结论。
