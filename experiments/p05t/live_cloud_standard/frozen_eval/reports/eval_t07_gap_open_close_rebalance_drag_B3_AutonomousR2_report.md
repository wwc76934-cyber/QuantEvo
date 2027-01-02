# 日内开收盘收益反转信号的衰减半衰期与换手成本平衡（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，日内收益率（close/open - 1）的短期滚动均值通常伴随极高换手率。请研究不同平滑周期下 0x→1x 交易成本拖累的变化规律，判断其毛超额是否足以覆盖双周调仓摩擦，若不能覆盖须如实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-rolling_mean(hfq_close / hfq_open - 1, 60))`
- **反证表达式**：`rank(-rolling_mean(hfq_close / hfq_open - 1, 120))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 120 / 联合 120 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.14% |
| `bt.beta` | 1.01860 |
| `bt.excess_0x` | -1.00% |
| `bt.excess_1x` | -3.75% |
| `bt.excess_2x` | -6.42% |
| `bt.ir` | -0.24790 |
| `bt.sharpe` | 0.20580 |
| `bt.turnover` | 10.81740 |
| `challenge.causal_high_vol_ic` | 0.02332 |
| `challenge.causal_low_vol_ic` | 0.02459 |
| `challenge.corr_log_float_mv` | -0.37900 |
| `challenge.corr_low_turn60` | 0.27610 |
| `challenge.corr_mom_230_20` | -0.49660 |
| `challenge.corr_ret5` | -0.12250 |
| `challenge.corr_rolling_beta60` | -0.03260 |
| `challenge.corr_vol10` | -0.27530 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.98980 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.31000 |
| `challenge.mean_ic` | 0.02428 |
| `challenge.nw_t10` | 1.85800 |
| `main.causal_high_vol_ic` | 0.04646 |
| `main.causal_low_vol_ic` | 0.02766 |
| `main.corr_log_float_mv` | -0.29200 |
| `main.corr_low_turn60` | 0.23560 |
| `main.corr_mom_230_20` | -0.31130 |
| `main.corr_ret5` | -0.18860 |
| `main.corr_rolling_beta60` | -0.03460 |
| `main.corr_vol10` | -0.27460 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.97890 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.91800 |
| `main.full_ic` | 0.00665 |
| `main.implied_turnover` | 4.68000 |
| `main.mean_ic` | 0.03230 |
| `main.nw_t10` | 2.38230 |
| `main.partial_ic` | 0.02368 |
| `main.partial_t` | 3.10800 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在中证500动态成分股中，日内收益（close/open-1）的短期滚动均值可能反映日内追涨/反转的过度反应而非可持续动量；对其取负号并延长平滑窗口，理论上可降低双周调仓换手并改善毛超额，但该假设需由成本后超额与残差IC共同检验。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_0x`、`bt.excess_1x`、`bt.turnover` · 适用范围：中证500动态成分股，2023-01-09至2025-12-23评估窗口，主项60日与挑战项120日平滑 · 边界限制：该假设的方向性判断依赖负号构造与平滑窗口选择，未覆盖其他平滑周期或信号变换。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60日平滑取负）平均秩相关为正且NW t(10)超过2，但完整控制残差IC明显低于部分控制残差IC且其t值不足2；同时0x、1x、2x成本下超额均为负，换手率处于极高水平，程序化裁决为rejects。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：主项60日平滑信号，全样本评估窗口 · 边界限制：主项IC为正但成本后超额为负，不能据此声称信号在扣除双周摩擦后仍有效；裁决rejects意味着历史门禁未全部通过。
- **[c3]**（置信度：`medium`）挑战项（120日平滑取负）平均秩相关为正但NW t(10)低于2，分期方向一致为正；其隐含换手低于主项，但反证语义裁决为unknown，且历史第7项对照未通过。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.implied_turnover`、`challenge.daily_rank_autocorr`、`main.implied_turnover` · 适用范围：挑战项120日平滑信号，全样本评估窗口 · 边界限制：延长平滑后统计显著性不足，且反证语义为unknown，不能据此确认负向信号在更长平滑下稳定有效。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）主项与挑战项的平均秩相关均为正，与“日内收益滚动均值取负后应具负IC”的原始方向假设不一致；同时主项与低换手、波动率、动量等风格因子存在明显相关，说明观测到的IC可能部分来自风格暴露或残差控制不足，而非纯粹的日内过度反应机制。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_mom_230_20`、`main.full_ic` · 适用范围：主项与挑战项信号，风格相关性与残差控制对比 · 边界限制：相关性不能确定因果来源；残差IC下降提示风格或控制变量解释力，但未做正式中介或正交化分解。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）本评估仅覆盖单一评估窗口与有限平滑周期（主项60日、挑战项120日），且完整控制残差IC与成本后超额均未通过门禁；因此不能外推至其他平滑周期、其他成分股池或更长样本期，也不能声称该信号可覆盖双周调仓摩擦。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.days` · 适用范围：评估窗口与平滑周期设定 · 边界限制：样本期与参数空间有限，未检验其他窗口、成本假设或市场状态切换。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应在更多平滑周期与滚动样本外窗口中，检验负向日内收益滚动均值在完整风格控制后的残差IC及1x/2x成本后超额，并做换手约束下的净收益稳健性测试，以区分真实过度反应与风格暴露。
  - 依据：`main.full_ic`、`main.partial_ic`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`challenge.implied_turnover` · 适用范围：未来样本外与参数稳健性检验 · 边界限制：需新增数据与计算资源，当前证据无法替代未来检验。
