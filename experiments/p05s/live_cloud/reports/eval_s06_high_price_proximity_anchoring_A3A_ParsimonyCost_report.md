# 当前收盘价距离中期阶段高点的相对接近度（高点锚定）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当前收盘价与其过去中期（如 60 至 120 个交易日）最高收盘价的比值（投资者高点锚定效应代理），在剥离传统动量与短期反转风格后，是否仍对未来五日超额收益具有独立预测能力？请设计距低点接近度等反证并评估双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(hfq_close, rolling_max(hfq_close, 120)))`
- **反证表达式**：`rank(safe_div(delta(hfq_close, 120), rolling_max(hfq_close, 120) - rolling_min(hfq_close, 120)))`
- **回看窗口 / 最小截面 / 成员口径**：主 120 / 反证 121 / 联合 121 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 7.59% |
| `bt.beta` | 0.78860 |
| `bt.excess_0x` | 2.28% |
| `bt.excess_1x` | -1.50% |
| `bt.excess_2x` | -5.14% |
| `bt.ir` | -0.15580 |
| `bt.sharpe` | 0.38010 |
| `bt.turnover` | 14.42300 |
| `challenge.causal_high_vol_ic` | -0.03141 |
| `challenge.causal_low_vol_ic` | -0.00087 |
| `challenge.corr_log_float_mv` | 0.36240 |
| `challenge.corr_low_turn60` | -0.10140 |
| `challenge.corr_mom_230_20` | 0.48440 |
| `challenge.corr_ret5` | 0.20880 |
| `challenge.corr_rolling_beta60` | -0.05020 |
| `challenge.corr_vol10` | 0.19710 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.97690 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 4.28000 |
| `challenge.mean_ic` | -0.00841 |
| `challenge.nw_t10` | -0.57430 |
| `main.causal_high_vol_ic` | -0.06227 |
| `main.causal_low_vol_ic` | 0.02255 |
| `main.corr_log_float_mv` | 0.23530 |
| `main.corr_low_turn60` | 0.26300 |
| `main.corr_mom_230_20` | 0.22220 |
| `main.corr_ret5` | 0.31760 |
| `main.corr_rolling_beta60` | -0.35060 |
| `main.corr_vol10` | -0.13080 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.97620 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.05100 |
| `main.full_ic` | 0.00929 |
| `main.implied_turnover` | 4.45000 |
| `main.mean_ic` | 0.00161 |
| `main.nw_t10` | 0.09740 |
| `main.partial_ic` | 0.00541 |
| `main.partial_t` | 0.58400 |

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

- **[c1]**（置信度：`low`）投资者以过去约半年（120个交易日）最高收盘价为心理锚点，当前价越接近该高点，锚定效应下卖压越弱、上行阻力越小，未来五日超额收益越高；该效应在剥离中期动量与短期反转后仍具独立预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01至2025-12评估窗口，五日持有期 · 边界限制：该假设在本样本中未获统计支持，仅作为待检验的研究起点保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（收盘价/120日最高收盘价）平均秩相关接近零且不显著，NW t(10)远低于常规阈值；分期方向不一致，2023-2024为正而2025转为显著负。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与分期检验 · 边界限制：主项IC量级极小，无法区分真实弱效应与噪声。
- **[c3]**（置信度：`high`）在部分控制与完整控制（中期动量、短期反转等）后，主项残差IC虽为正但均不显著，完整控制残差t(10)仅约1，未达到独立预测力的统计门槛。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：残差化检验 · 边界限制：残差IC为正但显著性不足，不能据此断言存在独立增量信息。
- **[c4]**（置信度：`high`）回测在零成本下超额为正，但计入1x与2x双周交易成本后超额转为负；组合换手与隐含换手均较高，成本负担足以吞噬毛超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：双周调仓回测，2023-01至2025-12 · 边界限制：成本假设为线性比例模型，未考虑冲击成本的规模非线性。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）距低点接近度反证项的平均IC为负且不显著，与预设的正向方向语义不符，反证语义裁决为unknown；因此无法用“距低点接近度”这一竞争性锚定解释来替代或佐证主项，主项与反证项均未呈现稳健方向性。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60` · 适用范围：反证方向性检验 · 边界限制：反证项本身不显著，不能据此排除锚定机制，只能说明当前证据不足以支持方向性竞争解释。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与短期反转、中期动量及低换手代理存在中等程度相关，且日度秩自相关很高，信号变化缓慢；这些结构使独立增量识别困难，并可能放大换手成本敏感性。
  - 依据：`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_low_turn60`、`main.daily_rank_autocorr` · 适用范围：因子相关结构与信号持续性 · 边界限制：相关性为全样本静态估计，未刻画时变相关。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同市场状态下，采用非线性锚定度量（如距高点分位数、回撤深度分段）并加入换手惩罚与交易成本敏感性分析，检验锚定效应是否在特定波动或流动性状态下才显现。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.corr_vol10` · 适用范围：后续研究设计 · 边界限制：属于研究建议，非当前证据结论。
