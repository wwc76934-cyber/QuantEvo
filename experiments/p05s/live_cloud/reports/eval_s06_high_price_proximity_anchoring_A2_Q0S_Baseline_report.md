# 当前收盘价距离中期阶段高点的相对接近度（高点锚定）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当前收盘价与其过去中期（如 60 至 120 个交易日）最高收盘价的比值（投资者高点锚定效应代理），在剥离传统动量与短期反转风格后，是否仍对未来五日超额收益具有独立预测能力？请设计距低点接近度等反证并评估双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-(0.5*log(safe_div(hfq_close, rolling_max(hfq_close, 60))) + 0.5*log(safe_div(hfq_close, rolling_max(hfq_close, 120)))))`
- **反证表达式**：`neutral(0.5*log(safe_div(hfq_close, rolling_min(hfq_close, 60))) + 0.5*log(safe_div(hfq_close, rolling_min(hfq_close, 120))))`
- **回看窗口 / 最小截面 / 成员口径**：主 120 / 反证 120 / 联合 120 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.55% |
| `bt.beta` | 1.20520 |
| `bt.excess_0x` | -1.23% |
| `bt.excess_1x` | -3.37% |
| `bt.excess_2x` | -5.46% |
| `bt.ir` | -0.14950 |
| `bt.sharpe` | 0.19750 |
| `bt.turnover` | 8.46220 |
| `challenge.causal_high_vol_ic` | -0.04666 |
| `challenge.causal_low_vol_ic` | -0.01728 |
| `challenge.corr_log_float_mv` | 0.24280 |
| `challenge.corr_low_turn60` | -0.18510 |
| `challenge.corr_mom_230_20` | 0.25870 |
| `challenge.corr_ret5` | 0.23710 |
| `challenge.corr_rolling_beta60` | 0.07800 |
| `challenge.corr_vol10` | 0.31520 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.97520 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.02000 |
| `challenge.mean_ic` | -0.02453 |
| `challenge.nw_t10` | -2.36150 |
| `main.causal_high_vol_ic` | 0.03895 |
| `main.causal_low_vol_ic` | -0.02837 |
| `main.corr_log_float_mv` | -0.20170 |
| `main.corr_low_turn60` | -0.21490 |
| `main.corr_mom_230_20` | -0.16730 |
| `main.corr_ret5` | -0.29100 |
| `main.corr_rolling_beta60` | 0.24380 |
| `main.corr_vol10` | 0.09290 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.97230 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.00100 |
| `main.full_ic` | -0.00867 |
| `main.implied_turnover` | 5.04000 |
| `main.mean_ic` | -0.01175 |
| `main.nw_t10` | -0.95310 |
| `main.partial_ic` | -0.00669 |
| `main.partial_t` | -0.73200 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）主项构造（当前收盘价相对过去60–120日最高收盘价比值的对数均值，经行业中性化并取负号）预期对未来五日超额收益具有负向预测力，即越接近中期高点、未来五日超额收益越低；该效应预期在剥离传统动量与短期反转后仍保留独立成分，并在高波动状态下更显著。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.causal_high_vol_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，日频信号、五日持有 · 边界限制：该论断为待检验假设，其成立与否由后续实证事实裁决；样本仅覆盖单一指数成分股与有限时间窗口。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关（main.mean_ic）为负但绝对值未达传统门槛，Newey-West t(10)（main.nw_t10）为负且不显著；分期方向不一致，2023–2024子期为负、2025子期转为正，故主项方向稳定性不足。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项信号在全样本与分期上的秩相关信息系数表现 · 边界限制：分期样本量不均衡（2023–2024天数明显多于2025），子期符号翻转可能受市场状态影响，不能据此断言效应不存在。
- **[c3]**（置信度：`high`）在加入控制变量后，主项残差信息系数（main.full_ic）为负且其t值（main.full_ctrl_t10）为负但不显著；部分控制残差（main.partial_ic、main.partial_t）同样为负且不显著。因此无法确认主项在剥离传统动量与短期反转后仍具独立负向预测力。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：控制行业与风格因子后的残差IC检验 · 边界限制：残差IC不显著既可能源于效应本身微弱，也可能源于控制变量与主项共线性导致的估计效率损失。
- **[c4]**（置信度：`high`）回测层面，主项在零成本、1倍与2倍交易成本下的超额收益（bt.excess_0x、bt.excess_1x、bt.excess_2x）均为负，且随成本上升进一步恶化；换手负担较高（bt.turnover、main.implied_turnover），信息比率与夏普比率偏低，表明双周调仓下该信号不具备可交易的经济价值。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：双周调仓回测，含交易成本敏感性 · 边界限制：回测结果依赖成本假设与调仓频率设定，未覆盖其他持有期或成本结构。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证（距低点接近度）按负向对照语义预期应为零效应，但实际观测到显著的负向平均秩相关与负的Newey-West t值，语义裁决为alert；这说明主项所捕捉的“高点锚定”方向并非唯一解释，价格位置类构造可能共同承载短期反转或波动率暴露，主项与反证的同向显著提示存在共同驱动因素而非独立锚定机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_mom_230_20` · 适用范围：反证语义检验与主项风格相关性 · 边界限制：反证语义裁决与历史七门禁相互独立，alert仅提示方向性竞争，不构成对主项机制的因果否定。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与短期反转（main.corr_ret5）、中期动量（main.corr_mom_230_20）、低换手（main.corr_low_turn60）及波动率（main.corr_vol10）均存在不可忽略的相关性，且日度秩自相关较高，意味着信号在时间上高度持续、有效独立信息有限；同时高波动与低波动状态下主项条件IC符号相反，状态依赖性使全样本平均效应被稀释。
  - 依据：`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_low_turn60`、`main.corr_vol10`、`main.daily_rank_autocorr`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：信号风格暴露与状态条件表现 · 边界限制：相关性为线性度量，可能低估非线性交互；状态划分依赖波动率代理变量。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更细的状态划分（如波动率分位、市场趋势阶段）下检验主项条件IC的稳定性，并采用更长持有期或降低调仓频率以缓解换手负担，同时构造与主项正交化的锚定代理以分离短期反转与波动率暴露。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.implied_turnover`、`main.corr_ret5` · 适用范围：后续研究设计建议 · 边界限制：属于研究建议，尚未经实证检验。
