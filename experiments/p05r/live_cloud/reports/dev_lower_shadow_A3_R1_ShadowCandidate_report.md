# 开发集 1：日内下影线承接结构（源自 P05-Q 主题一 / 案例 A）（P05-R E_R 结构化研究报告）

> **研究问题**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20))`
- **反证表达式**：`cs_zscore(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 0.76% |
| `bt.beta` | 0.83900 |
| `bt.excess_0x` | -3.98% |
| `bt.excess_1x` | -7.75% |
| `bt.excess_2x` | -11.37% |
| `bt.ir` | -1.22100 |
| `bt.sharpe` | 0.04020 |
| `bt.turnover` | 15.41540 |
| `challenge.causal_high_vol_ic` | 0.01120 |
| `challenge.causal_low_vol_ic` | 0.02342 |
| `challenge.corr_log_float_mv` | -0.01690 |
| `challenge.corr_low_turn60` | 0.29590 |
| `challenge.corr_mom_230_20` | 0.00550 |
| `challenge.corr_ret5` | -0.03180 |
| `challenge.corr_rolling_beta60` | -0.31550 |
| `challenge.corr_vol10` | -0.34980 |
| `challenge.coverage` | 0.99320 |
| `challenge.daily_rank_autocorr` | 0.95450 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 10.39000 |
| `challenge.mean_ic` | 0.02040 |
| `challenge.nw_t10` | 1.97160 |
| `main.causal_high_vol_ic` | -0.00088 |
| `main.causal_low_vol_ic` | 0.01059 |
| `main.corr_log_float_mv` | -0.00360 |
| `main.corr_low_turn60` | 0.17950 |
| `main.corr_mom_230_20` | 0.02850 |
| `main.corr_ret5` | -0.02940 |
| `main.corr_rolling_beta60` | -0.17660 |
| `main.corr_vol10` | -0.23280 |
| `main.coverage` | 0.99320 |
| `main.daily_rank_autocorr` | 0.95250 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.61400 |
| `main.full_ic` | -0.00589 |
| `main.implied_turnover` | 10.96000 |
| `main.mean_ic` | 0.00776 |
| `main.nw_t10` | 1.34100 |
| `main.partial_ic` | 0.00485 |
| `main.partial_t` | 1.28700 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）若日内下影线占比刻画的是盘中承接/买盘吸收结构，则经20日平滑与行业中性化后，该结构应在个股未来5日收益的横截面上保留区分度，且不应被行业或低波风格完全解释。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：中证500动态成分股，2023-01至2025-12评估窗口，20日平滑下影线占比信号 · 边界限制：该假设的可检验含义依赖信号构造（20日滚动均值、行业中性化）与5日持有期设定，未覆盖其他平滑窗口或其他持有期。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正但幅度有限，Newey-West t统计量未达到常规显著阈值；分期看方向一致为正，但2025年子期强度明显弱于2023-2024年。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号全样本与分期IC统计 · 边界限制：仅描述统计显著性，不构成对信号来源的因果判断；分期样本长度不均衡，2025年子期天数较少。
- **[c3]**（置信度：`high`）在加入传统量价控制变量后，主项信号的残差IC由正转负且不显著，完整控制残差IC为负、t统计量为负且未达显著阈值，部分控制残差IC虽为正但t值同样未达显著阈值；说明主项信号在控制传统量价因子后未表现出稳健的增量预测力。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号对传统量价因子的增量检验 · 边界限制：残差IC符号翻转可能受控制变量共线性与样本窗口影响，不能据此断言信号完全无效，只能说明在本控制集下增量证据不足。
- **[c4]**（置信度：`high`）回测层面，主项组合在零成本、1倍与2倍交易成本下的超额收益均为负，且随成本倍数上升而进一步恶化；组合换手水平较高，隐含换手与实现换手均处于较高区间，成本负担是费后收益为负的重要来源之一。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir` · 适用范围：主项组合在评估窗口内的费后表现与换手特征 · 边界限制：超额为负在零成本下已出现，说明成本并非唯一原因；换手估计依赖再平衡频率与权重构造假设。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义下的对照检验（challenge）平均秩相关为正且t值接近显著阈值，但语义裁决为unknown，不能据此认定稳健性通过；同时主项与低波、滚动beta等风格暴露存在负相关，与低换手指标呈正相关，提示信号可能部分承载低波/低换手风格暴露而非独立的盘中承接结构。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：反证对照与风格暴露的竞争性解释 · 边界限制：相关性为横截面秩相关，不能直接等同于因子暴露归因；反证语义裁决为unknown，方向性证据有限。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为rejects，历史七项门禁中仅分期方向一致性通过，主项IC幅度、NW显著性、部分与完整控制残差显著性、1x与2x成本超额等多项未通过；因此不能声称该信号已通过全部检验或具备可交易费后收益。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：整体门禁裁决与结论边界 · 边界限制：门禁阈值设定本身可能偏严，且评估窗口与样本分割方式会影响裁决结果。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长平滑窗口与更低换手构造下重估该信号，检验换手压缩能否改善费后超额，并在更严格的风格中性化（低波、换手、规模）后复核残差IC的符号与显著性。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`main.corr_vol10`、`main.corr_low_turn60` · 适用范围：信号改进与稳健性复核方向 · 边界限制：属于待检验设想，尚未在给定证据中验证。
