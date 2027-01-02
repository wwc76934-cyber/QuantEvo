# 换手率相对自身中长期中枢的突发异动偏离（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期换手率相对自身长期常态中枢的异常放大（关注度突发冲击）或极度萎缩，在剥离静态低换手因子（low_turn60）与市值暴露后，是否仍对未来五日收益具有可交易的独立预测力？请设计区分“换手率静态水平”与“换手率突发异常”的反证，并严格评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(ts_rank(turn, 60) >= 0.8, -(ts_rank(turn, 60) - 0.8) / 0.2, where(ts_rank(turn, 60) <= 0.2, (0.2 - ts_rank(turn, 60)) / 0.2, 0)))`
- **反证表达式**：`neutral(where(ts_rank(turn, 120) >= 0.8, -(ts_rank(turn, 120) - 0.8) / 0.2, where(ts_rank(turn, 120) <= 0.2, (0.2 - ts_rank(turn, 120)) / 0.2, 0)))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 120 / 联合 120 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.18% |
| `bt.beta` | 0.93450 |
| `bt.excess_0x` | 1.83% |
| `bt.excess_1x` | -3.70% |
| `bt.excess_2x` | -8.94% |
| `bt.ir` | -0.48750 |
| `bt.sharpe` | 0.24200 |
| `bt.turnover` | 21.53340 |
| `challenge.causal_high_vol_ic` | 0.03387 |
| `challenge.causal_low_vol_ic` | 0.01298 |
| `challenge.corr_log_float_mv` | -0.01630 |
| `challenge.corr_low_turn60` | -0.00390 |
| `challenge.corr_mom_230_20` | 0.01970 |
| `challenge.corr_ret5` | -0.13480 |
| `challenge.corr_rolling_beta60` | 0.01530 |
| `challenge.corr_vol10` | -0.17130 |
| `challenge.coverage` | 0.98730 |
| `challenge.daily_rank_autocorr` | 0.51560 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 19.66000 |
| `challenge.mean_ic` | 0.01814 |
| `challenge.nw_t10` | 4.17330 |
| `main.causal_high_vol_ic` | 0.05453 |
| `main.causal_low_vol_ic` | 0.01175 |
| `main.corr_log_float_mv` | -0.01410 |
| `main.corr_low_turn60` | -0.05990 |
| `main.corr_mom_230_20` | 0.04890 |
| `main.corr_ret5` | -0.26460 |
| `main.corr_rolling_beta60` | 0.02110 |
| `main.corr_vol10` | -0.19870 |
| `main.coverage` | 0.98730 |
| `main.daily_rank_autocorr` | 0.51540 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.52100 |
| `main.full_ic` | 0.00509 |
| `main.implied_turnover` | 20.82000 |
| `main.mean_ic` | 0.02231 |
| `main.nw_t10` | 2.97170 |
| `main.partial_ic` | 0.01660 |
| `main.partial_t` | 3.89800 |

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

- **[c1]**（置信度：`medium`）在中证500动态成分股中，换手率相对自身长期常态中枢的极端偏离（非参数秩位置）可能包含独立于静态低换手水平与市值暴露的短期信息：异常放大对应关注度突发冲击、未来五日收益偏负，极度萎缩对应关注度缺失、未来五日收益偏正，因此需用不对称双尾构造而非单边比值。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：中证500动态成分股，60日滚动换手秩位置，未来五日收益预测 · 边界限制：该假设的独立增量在完整控制后显著衰减，且未通过成本门禁，不能视为已证实的可交易机制。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且NW t(10)显著，部分控制残差IC为正且t显著；但加入完整控制后残差IC大幅缩小、t值降至不显著，历史门禁中“完整控制残差IC>0且t>=2”未通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在2023-01至2025-12样本内的IC与残差IC表现 · 边界限制：完整控制后残差IC的显著性不足，说明独立于静态低换手与市值的增量信息有限。
- **[c3]**（置信度：`high`）回测在0x成本下超额为正，但在1x与2x交易成本下超额均为负，且换手负担很高（隐含换手与组合换手均处于高位），历史门禁中“1x与2x成本下超额均为正”未通过，程序化裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir` · 适用范围：主项策略在给定成本假设下的超额收益与换手负担 · 边界限制：高换手使成本侵蚀超过毛超额，策略在现实成本下不具备可交易性；裁决为rejects，不能声称全部门禁通过。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义为robustness且方向预期为正，观测到的反证平均IC与NW t(10)均为正并判定为aligned；这支持信号在更长回看窗口下具有稳健性，但也提示主项结果可能部分反映与换手相关的短期反转或波动暴露，而非纯粹的关注度突发机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_low_turn60` · 适用范围：反证对照与主项相关性结构 · 边界限制：反证语义仅用于稳健性对照，不替代主项门禁；相关性结构不能单独确立因果机制。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与静态低换手因子、短期收益及波动暴露存在不可忽略的相关性，且主项日度秩自相关较高，说明信号在时间上持续性较强、换手负担难以通过低频化显著缓解；此外完整控制后残差IC不显著，独立预测力的证据强度受限。
  - 依据：`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_vol10`、`main.daily_rank_autocorr`、`main.full_ic` · 适用范围：主项信号的相关性结构与持续性特征 · 边界限制：相关性为样本内统计，未做因果识别；高自相关与高换手并存，成本敏感性可能被低估或高估。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更长回看窗口与不同成本假设下检验不对称双尾构造的增量信息，并针对高换手设计换手抑制或事件窗口过滤，以区分关注度突发机制与短期反转/波动暴露的竞争解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续验证设计 · 边界限制：属于研究建议，尚未在给定证据中检验。
