# 距中期最低收盘价涨幅（反弹幅度）的风格暴露与伪 Alpha 识别（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，当前收盘价相对过去中期（60至120日）最低收盘价的累计反弹幅度（close / rolling_min(close, N) - 1），请严格检验其在剥离传统动量、短期反转与波动率暴露后是真实独立 Alpha 还是已知风格组合的伪 Alpha，须给出风格吸收证据。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-lag(hfq_close / rolling_min(hfq_close, 90) - 1 - spearman_corr(hfq_close / rolling_min(hfq_close, 90) - 1, rolling_std(ret(hfq_close, 1), 10), 60) * rolling_std(ret(hfq_close, 1), 10) - spearman_corr(hfq_close / rolling_min(hfq_close, 90) - 1, ret(hfq_close, 5), 60) * ret(hfq_close, 5) - spearman_corr(hfq_close / rolling_min(hfq_close, 90) - 1, ret(hfq_close, 60), 60) * ret(hfq_close, 60), 1))`
- **反证表达式**：`rank(-lag(hfq_close / rolling_min(hfq_close, 90) - 1 - spearman_corr(hfq_close / rolling_min(hfq_close, 90) - 1, rolling_std(ret(hfq_close, 1), 10), 60) * rolling_std(ret(hfq_close, 1), 10), 1))`
- **回看窗口 / 最小截面 / 成员口径**：主 150 / 反证 150 / 联合 150 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 7.48% |
| `bt.beta` | 0.80190 |
| `bt.excess_0x` | 2.37% |
| `bt.excess_1x` | -1.60% |
| `bt.excess_2x` | -5.43% |
| `bt.ir` | -0.22830 |
| `bt.sharpe` | 0.39330 |
| `bt.turnover` | 15.31030 |
| `challenge.causal_high_vol_ic` | 0.04302 |
| `challenge.causal_low_vol_ic` | 0.03822 |
| `challenge.corr_log_float_mv` | -0.24840 |
| `challenge.corr_low_turn60` | 0.31330 |
| `challenge.corr_mom_230_20` | -0.28110 |
| `challenge.corr_ret5` | -0.24570 |
| `challenge.corr_rolling_beta60` | -0.24160 |
| `challenge.corr_vol10` | -0.45780 |
| `challenge.coverage` | 0.99970 |
| `challenge.daily_rank_autocorr` | 0.96760 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.86000 |
| `challenge.mean_ic` | 0.03940 |
| `challenge.nw_t10` | 2.66980 |
| `main.causal_high_vol_ic` | -0.00531 |
| `main.causal_low_vol_ic` | 0.03693 |
| `main.corr_log_float_mv` | -0.08130 |
| `main.corr_low_turn60` | 0.32980 |
| `main.corr_mom_230_20` | -0.15290 |
| `main.corr_ret5` | 0.07560 |
| `main.corr_rolling_beta60` | -0.32200 |
| `main.corr_vol10` | -0.40610 |
| `main.coverage` | 0.99970 |
| `main.daily_rank_autocorr` | 0.96080 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.47900 |
| `main.full_ic` | 0.00251 |
| `main.implied_turnover` | 7.96000 |
| `main.mean_ic` | 0.02651 |
| `main.nw_t10` | 1.78280 |
| `main.partial_ic` | 0.01283 |
| `main.partial_t` | 2.18000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在中证500动态成分股中，收盘价相对过去60–120日最低收盘价的累计反弹幅度，在剥离波动率、短期反转与中期动量暴露后，仍可能包含独立的超买反转Alpha；本轮假设方向为负，即反弹幅度越大、越接近阶段高位，未来5日收益越低。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：中证500动态成分股，5日预测窗口，2023-01至2025-12评估窗口 · 边界限制：该假设为方向性研究假设，需以全控制残差与成本后超额作为最终裁决依据，不能仅凭原始IC方向确认。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在评估窗口内的平均秩相关为正且绝对值高于常规阈值，但Newey-West t统计量未达到常规显著性门槛；分期看，2023–2024年为正且显著，2025年转为负向且不显著，方向一致性未通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号，全样本与分期子样本 · 边界限制：分期方向不一致表明信号稳定性不足，不能将全样本平均IC直接外推为稳定Alpha。
- **[c3]**（置信度：`high`）在部分控制残差中，主项信号仍为正且t统计量超过常规门槛；但在完整控制残差中，IC大幅衰减至接近零且t统计量远低于常规门槛，说明加入全部风格控制后独立信息基本消失。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号的部分控制与完整控制残差检验 · 边界限制：部分控制残差显著而完整控制残差不显著，提示信号对控制变量集合敏感，不能据此认定存在独立Alpha。
- **[c4]**（置信度：`high`）回测层面，主项信号在零成本下超额为正，但在1倍与2倍交易成本下超额均转为负；换手率处于较高水平，信息比率与夏普比率均未显示稳健的风险调整后优势。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项信号回测，含交易成本情景 · 边界限制：成本后超额为负且换手较高，表明该信号在可交易层面缺乏经济显著性。
- **[c6]**（置信度：`medium`）反证对照信号的平均秩相关为正且Newey-West t统计量超过常规门槛，两个分期均为正；但其语义裁决为unknown，且该对照仅作为增量/稳健性参考，不替代主项门禁裁决。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：反证对照信号，独立语义评估 · 边界限制：反证语义裁决为unknown，不能据此推断主项信号通过全部门禁。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项信号与波动率、滚动贝塔、中期动量及短期反转等风格暴露存在明显相关性，且在高波动与低波动分组中的条件IC方向分化；结合完整控制残差IC接近零，更符合“已知风格组合的伪Alpha”这一竞争性解释，而非独立超买反转Alpha。
  - 依据：`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_mom_230_20`、`main.corr_ret5`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.full_ic` · 适用范围：主项信号的风格暴露与条件IC结构 · 边界限制：相关性证据不能单独证明因果吸收，需结合完整控制残差与成本后表现综合判断。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t统计量、分期方向一致性、完整控制残差显著性以及1倍/2倍成本后超额均未通过；因此不能声称该信号已通过全部检验或具备可交易的独立Alpha。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：本轮统一协议门禁裁决 · 边界限制：裁决基于当前评估窗口与给定控制变量集合，结论受样本期与风格定义影响。

### 下一步可证伪检验建议

- **[c8]**（置信度：`low`）后续可在更长样本与不同市场状态下，检验反弹幅度信号在更细粒度波动率分层与行业中性化后的残差表现，并评估降低换手后的成本敏感性，以区分风格吸收与真实独立Alpha。
  - 依据：`main.corr_vol10`、`main.full_ic`、`bt.turnover`、`bt.excess_2x` · 适用范围：后续研究设计建议 · 边界限制：属于未来检验方向，不构成当前证据支持。
