# 换手率相对自身中长期中枢的突发异动偏离（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期换手率相对自身长期常态中枢的异常放大（关注度突发冲击）或极度萎缩，在剥离静态低换手因子（low_turn60）与市值暴露后，是否仍对未来五日收益具有可交易的独立预测力？请设计区分“换手率静态水平”与“换手率突发异常”的反证，并严格评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(turn, rolling_mean(turn, 60)) - 1, 20))`
- **反证表达式**：`neutral(-rolling_mean(safe_div(turn, rolling_mean(turn, 60)) - 1, 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 64 / 联合 79 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.33% |
| `bt.beta` | 1.04860 |
| `bt.excess_0x` | -3.32% |
| `bt.excess_1x` | -6.31% |
| `bt.excess_2x` | -9.21% |
| `bt.ir` | -0.94150 |
| `bt.sharpe` | 0.09990 |
| `bt.turnover` | 12.12960 |
| `challenge.causal_high_vol_ic` | 0.04447 |
| `challenge.causal_low_vol_ic` | 0.00521 |
| `challenge.corr_log_float_mv` | -0.02530 |
| `challenge.corr_low_turn60` | -0.08740 |
| `challenge.corr_mom_230_20` | 0.04230 |
| `challenge.corr_ret5` | -0.15990 |
| `challenge.corr_rolling_beta60` | 0.04610 |
| `challenge.corr_vol10` | -0.24240 |
| `challenge.coverage` | 0.99170 |
| `challenge.daily_rank_autocorr` | 0.94630 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 16.45000 |
| `challenge.mean_ic` | 0.01490 |
| `challenge.nw_t10` | 2.50080 |
| `main.causal_high_vol_ic` | 0.02767 |
| `main.causal_low_vol_ic` | 0.01119 |
| `main.corr_log_float_mv` | -0.02890 |
| `main.corr_low_turn60` | -0.03880 |
| `main.corr_mom_230_20` | 0.03920 |
| `main.corr_ret5` | -0.05050 |
| `main.corr_rolling_beta60` | 0.04140 |
| `main.corr_vol10` | -0.21960 |
| `main.coverage` | 0.99170 |
| `main.daily_rank_autocorr` | 0.99010 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.46500 |
| `main.full_ic` | 0.00218 |
| `main.implied_turnover` | 8.18000 |
| `main.mean_ic` | 0.01526 |
| `main.nw_t10` | 2.71420 |
| `main.partial_ic` | 0.01548 |
| `main.partial_t` | 3.00400 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，个股换手率相对自身60日常态中枢的异常放大（关注度突发冲击）在5日尺度上表现为过度关注后的短期反转；取负号后的异常换手（或极度萎缩端）在剥离静态低换手与市值暴露后仍应具有正向可交易预测力，且该负向关系不应被波动风格完全吸收。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：动态中证500成分股，5日预测窗口，样本外评估窗口2023-01-09至2025-12-23 · 边界限制：该假设的完整控制残差与成本后超额未获支持，见后续论断。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号（20日平滑的负向异常换手）在样本外平均秩相关为正且Newey-West t统计量显著，分期方向一致为正；在仅控制部分暴露时残差IC仍为正且显著，但在同时控制静态低换手、市值、波动、动量、短期反转与滚动贝塔的完整控制残差中，IC接近零且t统计量不显著，未能通过完整控制残差门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，样本外评估窗口 · 边界限制：完整控制残差IC的符号为正但幅度极小且不显著，不能据此断言独立预测力成立。
- **[c3]**（置信度：`high`）主项组合在零成本、1倍与2倍交易成本下的超额收益均为负，且随成本上升而进一步恶化；组合换手率与隐含换手负担处于较高水平，换手成本门禁未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项组合回测，76次调仓，样本外窗口 · 边界限制：零成本超额已为负，说明成本并非唯一拖累因素。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义检验（方向性反证）显示，以5日平滑构造的负向异常换手信号平均秩相关为正且Newey-West t统计量显著，语义判定为与预期方向一致；但该反证与主项共享同一换手异常构造，其显著性不能替代完整控制残差与成本门禁的通过，也不能排除信号主要由波动风格或短期反转暴露驱动的竞争性解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_ret5`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：反证信号与主项信号的风格相关性对比 · 边界限制：反证语义判定与历史七门禁参考严格分离，不构成对主项独立性的证明。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为拒绝：完整控制残差门禁与1倍/2倍成本超额门禁均未通过；同时信号与波动风格及短期反转存在明显相关性，且与静态低换手因子的相关性为负（指向更高原始换手），因此不能声称“剥离静态低换手与市值后仍具独立可交易预测力”这一结论已被验证。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_ret5` · 适用范围：主项信号整体评估结论 · 边界限制：本论断仅陈述门禁结果与相关性事实，不对未通过的机制做因果推断。
