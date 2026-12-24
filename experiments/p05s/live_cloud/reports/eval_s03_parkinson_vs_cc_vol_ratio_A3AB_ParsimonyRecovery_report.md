# 高低振幅波动与收盘对收盘波动率之比（日内噪声比）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股基于最高价/最低价振幅衡量的日内波动幅度（log(high/low) 滚动均值）与传统收盘对收盘收益率标准差之比，是否刻画了日内无方向噪声摩擦并对未来五日收益具有独立于静态波动率的预测能力？请设计竞争反证并检验双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 60), rolling_std(safe_div(hfq_close, hfq_open) - 1, 60)))`
- **反证表达式**：`neutral(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 60), rolling_std(ret(hfq_close, 1), 60)))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 61 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 9.47% |
| `bt.beta` | 0.83640 |
| `bt.excess_0x` | 2.82% |
| `bt.excess_1x` | 0.22% |
| `bt.excess_2x` | -2.31% |
| `bt.ir` | -0.03710 |
| `bt.sharpe` | 0.49900 |
| `bt.turnover` | 9.90580 |
| `challenge.causal_high_vol_ic` | 0.00488 |
| `challenge.causal_low_vol_ic` | 0.02563 |
| `challenge.corr_log_float_mv` | 0.06530 |
| `challenge.corr_low_turn60` | 0.24770 |
| `challenge.corr_mom_230_20` | 0.09680 |
| `challenge.corr_ret5` | -0.00780 |
| `challenge.corr_rolling_beta60` | -0.31850 |
| `challenge.corr_vol10` | -0.22040 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.97920 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 4.80000 |
| `challenge.mean_ic` | 0.02051 |
| `challenge.nw_t10` | 3.12070 |
| `main.causal_high_vol_ic` | 0.01244 |
| `main.causal_low_vol_ic` | 0.02699 |
| `main.corr_log_float_mv` | 0.08290 |
| `main.corr_low_turn60` | 0.18380 |
| `main.corr_mom_230_20` | 0.10520 |
| `main.corr_ret5` | -0.00050 |
| `main.corr_rolling_beta60` | -0.26220 |
| `main.corr_vol10` | -0.18900 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.97690 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.11200 |
| `main.full_ic` | 0.00775 |
| `main.implied_turnover` | 5.10000 |
| `main.mean_ic` | 0.02340 |
| `main.nw_t10` | 4.36680 |
| `main.partial_ic` | 0.01444 |
| `main.partial_t` | 3.83700 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，60日平滑的日内振幅(log(high/low)均值)与同日日内收益标准差之比，经行业中性化后刻画的是剔除方向性漂移的日内无方向噪声摩擦，并应对未来5日收益具有独立于静态波动率(corr_vol10)的正向预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.corr_vol10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，60日平滑主项构造 · 边界限制：该论断为待检验假设，其机制解释（无方向噪声摩擦）尚未被直接识别，仅能通过统计独立性与残差预测力间接支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且统计显著，分期方向一致为正；在部分控制与完整控制残差检验中，残差IC均为正且t值达到显著性门槛，表明主项在控制静态波动率等变量后仍保留增量预测信息。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本与残差检验，评估窗口内717个交易日 · 边界限制：残差IC为正仅说明增量信息存在，不能据此断言该信息唯一来源于日内无方向噪声机制；且主项与corr_vol10呈负相关，控制变量间存在共线性。
- **[c3]**（置信度：`high`）双周交易成本检验未通过：0x成本下毛超额为正，1x成本下超额仅微幅为正，2x成本下超额转为负；组合换手水平较高，且主项与低换手代理变量呈正相关，指向更高原始换手，成本负担是策略净收益的主要拖累。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.corr_low_turn60`、`main.implied_turnover` · 适用范围：双周调仓回测，76次调仓，2023-01-16至2025-12-22执行区间 · 边界限制：程序化裁决为rejects，不能声称全部门禁通过；换手与成本假设基于给定成本模型，未考虑冲击成本的规模非线性。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（以收盘对收盘收益率标准差为分母的变体）同样呈现正的平均秩相关与显著的NW t值，其增量语义判定为unknown；这构成对主项机制解释的竞争性反证——主项的预测力可能部分来自分母构造差异或共同的低波动/流动性暴露，而非独有的日内无方向噪声摩擦。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`main.corr_vol10` · 适用范围：反证变体与主项的对照，评估窗口内717个交易日 · 边界限制：反证语义判定为unknown，不能据此确认或排除任一机制；反证项在2025子期显著性明显减弱，竞争解释的稳健性有限。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与静态波动率代理呈负相关、与低换手代理呈正相关，且日度秩自相关较高，说明信号具有较强的持续性但换手压缩空间有限；更长平滑窗口能否把双周换手压至目标水平并使0x毛超额覆盖1x成本，在本证据包中未获支持。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.daily_rank_autocorr`、`bt.turnover`、`bt.excess_1x` · 适用范围：主项相关性结构与回测换手特征 · 边界限制：未直接测试更长平滑窗口的换手与成本表现，相关推断属外推；相关性为全样本统计，未做分期稳定性检验。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应测试更长平滑窗口（如120日）对双周换手与1x/2x成本下超额的影响，并对主项与反证项做正交化分解，以区分日内无方向噪声机制与低波动/流动性暴露的贡献。
  - 依据：`bt.turnover`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic`、`main.full_ic` · 适用范围：策略改进与机制识别方向 · 边界限制：属于研究设计建议，尚无对应实证结果；正交化分解可能受共线性与样本期限制。
