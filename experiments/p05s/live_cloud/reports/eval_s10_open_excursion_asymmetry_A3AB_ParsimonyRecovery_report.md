# 开盘后向上冲高幅度与向下探底幅度的不对称比（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股盘中相对开盘价的最大向上冲高幅度 (high/open - 1) 与最大向下探底幅度 (1 - low/open) 之间的中期不对称差值，是否反映了盘中买盘/卖盘主动冲击的持续失衡并对未来五日收益具备独立预测力？请设计反证并检验双周换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_mean(1 - hfq_low / hfq_open, 60) - rolling_mean(hfq_high / hfq_open - 1, 60), rolling_std(hfq_high / hfq_low - 1, 60)))`
- **反证表达式**：`neutral(safe_div(rolling_mean(1 - hfq_low / hfq_open, 60) - rolling_mean(hfq_high / hfq_open - 1, 60), rolling_mean(hfq_high / hfq_low - 1, 60)))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.57% |
| `bt.beta` | 0.94850 |
| `bt.excess_0x` | -2.67% |
| `bt.excess_1x` | -5.18% |
| `bt.excess_2x` | -7.62% |
| `bt.ir` | -0.59860 |
| `bt.sharpe` | 0.16190 |
| `bt.turnover` | 10.05650 |
| `challenge.causal_high_vol_ic` | 0.02824 |
| `challenge.causal_low_vol_ic` | 0.01723 |
| `challenge.corr_log_float_mv` | -0.22290 |
| `challenge.corr_low_turn60` | 0.23390 |
| `challenge.corr_mom_230_20` | -0.22240 |
| `challenge.corr_ret5` | -0.12980 |
| `challenge.corr_rolling_beta60` | -0.04780 |
| `challenge.corr_vol10` | -0.23820 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.98370 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 3.87000 |
| `challenge.mean_ic` | 0.01995 |
| `challenge.nw_t10` | 2.29840 |
| `main.causal_high_vol_ic` | 0.02206 |
| `main.causal_low_vol_ic` | 0.01204 |
| `main.corr_log_float_mv` | -0.23300 |
| `main.corr_low_turn60` | 0.20940 |
| `main.corr_mom_230_20` | -0.23080 |
| `main.corr_ret5` | -0.12840 |
| `main.corr_rolling_beta60` | -0.03060 |
| `main.corr_vol10` | -0.22270 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.98330 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.16300 |
| `main.full_ic` | 0.00100 |
| `main.implied_turnover` | 3.96000 |
| `main.mean_ic` | 0.01451 |
| `main.nw_t10` | 1.64580 |
| `main.partial_ic` | 0.01716 |
| `main.partial_t` | 2.56500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）盘中主动冲击的持续失衡（向下探底幅度减去向上冲高幅度的60日平滑差值，行业中性化后）对未来5日收益具有正向预测力，且该预测力在控制常见风格暴露后仍应保留；将平滑窗口从20日延长至60日应保持方向与残差IC符号，并把双周换手压至14x以下，使0x毛超额足以覆盖1x交易成本。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01至2025-12评估窗口，5日持有期，行业中性化 · 边界限制：该假设的换手与成本覆盖部分被程序化裁决否定，需区分方向性假设与成本可行性假设。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正但未达到NW t(10)>=2的门槛；分期方向一致为正，2025年子期IC与t值均高于2023-2024年子期。部分控制残差IC为正且t值超过2，但完整控制残差IC接近零且t值远低于2，说明主项预测力在加入全部控制变量后基本消失。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，评估窗口全样本与两个子期 · 边界限制：仅反映统计显著性，不构成因果机制证据；完整控制后残差IC的衰减可能源于控制变量与信号共线。
- **[c3]**（置信度：`high`）回测层面主项在0x、1x、2x交易成本下的超额收益均为负，且随成本倍数上升而进一步恶化；双周换手处于两位数水平，换手负担是超额为负的重要来源之一。程序化裁决为rejects，历史七项门禁中NW t、完整控制残差与成本超额三项未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe`、`bt.ann_return` · 适用范围：主项信号回测，76次再平衡，含交易成本情景 · 边界限制：负超额不能单独归因于换手，也可能来自信号本身方向或样本期市场环境；此处仅陈述成本情景下的观测结果。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义检验（以滚动均值而非滚动标准差归一化的同窗口变体）在预期正方向下观测到显著为正的平均IC与NW t值，语义裁决为aligned；但该反证仅用于稳健性/方向一致性检验，不能替代主项的门禁通过，也不能排除主项预测力部分来自与低波动、低换手、低动量等风格暴露的共线。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_log_float_mv` · 适用范围：反证变体与主项风格相关性对照 · 边界限制：反证与主项归一化方式不同，二者IC差异不能直接解读为机制差异；风格相关性为横截面相关，未做因果识别。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与反证的日度秩自相关均处于高位，隐含换手低于回测实际换手，说明信号排序稳定性与组合层面换手之间存在缺口；同时信号与低波动、低换手、低动量及小市值暴露存在中等程度相关，完整控制后残差IC接近零，独立预测力的证据不充分。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`bt.turnover`、`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.full_ic` · 适用范围：信号稳定性、换手实现与风格暴露诊断 · 边界限制：隐含换手与实际换手的差异可能来自再平衡规则、成分股调整与权重约束，未做逐项分解。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续应检验在更严格换手约束（如换手惩罚、缓冲带或更长平滑窗口）下，主项0x毛超额能否转正并覆盖1x成本，同时用分行业、分市值与分波动子样本检验残差IC的稳定性，以判断完整控制后IC衰减是共线所致还是信号本身弱。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.turnover`、`main.full_ic`、`main.partial_ic`、`main.coverage` · 适用范围：后续研究设计建议 · 边界限制：属于待检验方向，当前证据不足以支持结论。
