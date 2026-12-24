# 开盘后向上冲高幅度与向下探底幅度的不对称比（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股盘中相对开盘价的最大向上冲高幅度 (high/open - 1) 与最大向下探底幅度 (1 - low/open) 之间的中期不对称差值，是否反映了盘中买盘/卖盘主动冲击的持续失衡并对未来五日收益具备独立预测力？请设计反证并检验双周换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(1 - hfq_low / hfq_open, 60) - rolling_mean(hfq_high / hfq_open - 1, 60))`
- **反证表达式**：`neutral(rolling_mean(hfq_high / hfq_open - 1, 60) - rolling_mean(1 - hfq_low / hfq_open, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.42% |
| `bt.beta` | 1.05010 |
| `bt.excess_0x` | -3.89% |
| `bt.excess_1x` | -6.23% |
| `bt.excess_2x` | -8.52% |
| `bt.ir` | -0.72130 |
| `bt.sharpe` | 0.10130 |
| `bt.turnover` | 9.50160 |
| `challenge.causal_high_vol_ic` | -0.02619 |
| `challenge.causal_low_vol_ic` | -0.02106 |
| `challenge.corr_log_float_mv` | 0.21620 |
| `challenge.corr_low_turn60` | -0.24720 |
| `challenge.corr_mom_230_20` | 0.23220 |
| `challenge.corr_ret5` | 0.11380 |
| `challenge.corr_rolling_beta60` | 0.05520 |
| `challenge.corr_vol10` | 0.25100 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.98550 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 3.56000 |
| `challenge.mean_ic` | -0.02233 |
| `challenge.nw_t10` | -2.69650 |
| `main.causal_high_vol_ic` | 0.02619 |
| `main.causal_low_vol_ic` | 0.02106 |
| `main.corr_log_float_mv` | -0.21620 |
| `main.corr_low_turn60` | 0.24720 |
| `main.corr_mom_230_20` | -0.23220 |
| `main.corr_ret5` | -0.11380 |
| `main.corr_rolling_beta60` | -0.05520 |
| `main.corr_vol10` | -0.25100 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.98550 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.32600 |
| `main.full_ic` | 0.00771 |
| `main.implied_turnover` | 3.56000 |
| `main.mean_ic` | 0.02233 |
| `main.nw_t10` | 2.69650 |
| `main.partial_ic` | 0.02508 |
| `main.partial_t` | 3.75900 |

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

- **[c1]**（置信度：`medium`）原假设认为，若盘中向上冲高幅度持续大于向下探底幅度（买盘主动冲击占优）在中证500成分股中并非未来五日收益的正向预测，而是反映短期过度追高后的反转/拥挤，则取反后的信号应具有正向 RankIC 与正向毛超额；若取反后仍无正向预测力，则原不对称指标对未来五日收益无独立信息，应停止。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`bt.excess_0x` · 适用范围：动态中证500成分股，60日滚动窗口的不对称差值信号，未来五日收益预测 · 边界限制：该假设以取反信号方向为判据，但取反信号与主项在构造上互为镜像，其 IC 符号必然相反，因此该反证设计本身对“方向”的检验力有限，需结合成本与残差控制综合判断。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正且统计显著，但取反方向的反证语义判定为 opposed：取反信号的平均秩相关为负且 NW t(10) 显著为负，与反证预期的正向方向相反。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：全样本评估窗口，动态中证500成分股 · 边界限制：反证语义判定仅针对方向，不替代正向门禁；主项与反证互为镜像，符号相反属构造必然，不能单独作为机制证据。
- **[c3]**（置信度：`high`）在完整控制变量下，主项残差 IC 为正但未达到显著性门槛，full_ctrl_t10 低于 2；部分控制残差 IC 为正且显著。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：全样本评估窗口，控制变量回归残差 · 边界限制：完整控制后显著性消失，说明主项信息与已知风格/流动性因子存在重叠，独立增量预测力未被确认。
- **[c4]**（置信度：`high`）回测在 0x、1x、2x 交易成本下的超额收益均为负，且换手负担较高，implied_turnover 与 bt.turnover 均处于较高水平；程序化裁决为 rejects，历史七项门禁中完整控制残差与成本两项未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：回测边界内的双周调仓组合 · 边界限制：负超额在零成本下已存在，成本并非唯一拖累；换手高进一步放大 1x/2x 成本下的损失。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项与低换手、动量、波动率等风格因子存在明显相关性，且与低换手相关性为负，指向更高原始换手；因此主项的正向秩相关可能部分来自对高换手/高波动/短期动量暴露的代理，而非盘中买卖冲击失衡的独立信息。
  - 依据：`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_log_float_mv`、`main.corr_rolling_beta60` · 适用范围：全样本评估窗口的风格相关性诊断 · 边界限制：相关性为横截面统计关联，不能直接证明因果替代关系；需通过正交化或分层检验进一步区分。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）主项与反证信号互为镜像构造，二者 IC 符号必然相反，因此反证语义的 opposed 判定在方向上不构成独立证据；同时完整控制残差与成本门禁未通过，程序化裁决为 rejects，不能声称全部门禁通过。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：研究设计与门禁解释 · 边界限制：镜像构造限制了方向反证的信息量；结论应限定为在给定控制与成本设定下未获独立预测力支持。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可构造非镜像的独立反证（如对主项做风格正交化后的残差信号、或改变窗口与调仓频率），并在分层样本中检验高换手/高波动暴露剥离后是否仍存在正向残差 IC 与正超额。
  - 依据：`main.partial_ic`、`main.full_ic`、`main.corr_low_turn60`、`main.corr_vol10`、`bt.turnover` · 适用范围：后续验证设计 · 边界限制：需重新评估样本外稳定性与成本敏感性，当前证据不足以支持实盘部署。
