# 动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交易的独立预测价值？请分析风格重叠、换手与真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-safe_div(hfq_close / hfq_open - 1 - rolling_mean(hfq_close / hfq_open - 1, 20), rolling_std(hfq_close / hfq_open - 1, 20)) * where(safe_div(turn, rolling_mean(turn, 20)) > 1.5, 0.3, 1))`
- **反证表达式**：`neutral(safe_div(hfq_close / hfq_open - 1 - rolling_mean(hfq_close / hfq_open - 1, 20), rolling_std(hfq_close / hfq_open - 1, 20)) * where(safe_div(turn, rolling_mean(turn, 20)) > 1.5, 0.3, 1))`
- **回看窗口 / 最小截面 / 成员口径**：20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 12.65% |
| `bt.beta` | 0.95230 |
| `bt.excess_0x` | 9.15% |
| `bt.excess_1x` | 2.94% |
| `bt.excess_2x` | -2.93% |
| `bt.ir` | 0.38710 |
| `bt.sharpe` | 0.58330 |
| `bt.turnover` | 22.57330 |
| `challenge.causal_high_vol_ic` | -0.00684 |
| `challenge.causal_low_vol_ic` | -0.00244 |
| `challenge.corr_log_float_mv` | -0.00450 |
| `challenge.corr_low_turn60` | 0.01540 |
| `challenge.corr_mom_230_20` | 0.01220 |
| `challenge.corr_ret5` | 0.18940 |
| `challenge.corr_rolling_beta60` | -0.00550 |
| `challenge.corr_vol10` | -0.03050 |
| `challenge.coverage` | 0.99800 |
| `challenge.daily_rank_autocorr` | -0.00150 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.36000 |
| `challenge.mean_ic` | -0.00352 |
| `challenge.nw_t10` | -0.97500 |
| `main.causal_high_vol_ic` | 0.00684 |
| `main.causal_low_vol_ic` | 0.00244 |
| `main.corr_log_float_mv` | 0.00450 |
| `main.corr_low_turn60` | -0.01540 |
| `main.corr_mom_230_20` | -0.01220 |
| `main.corr_ret5` | -0.18940 |
| `main.corr_rolling_beta60` | 0.00550 |
| `main.corr_vol10` | 0.03050 |
| `main.coverage` | 0.99800 |
| `main.daily_rank_autocorr` | -0.00150 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.01500 |
| `main.full_ic` | 0.00286 |
| `main.implied_turnover` | 25.36000 |
| `main.mean_ic` | 0.00352 |
| `main.nw_t10` | 0.97500 |
| `main.partial_ic` | 0.00361 |
| `main.partial_t` | 1.14400 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）在中证500内，个股日内收益相对自身20日常态的负向偏离在换手未极端放大时可能被过度反应，未来5日存在修复收益；当换手率超过20日均值1.5倍时该偏离更可能由信息驱动，应压降权重。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.full_ic` · 适用范围：中证500成分股，2023-01-09至2025-12-23，5日预测窗口 · 边界限制：该假设在签名统计与门禁裁决中未获支持，仅作为待检验的研究假设陈述。

### 条件性前提与机制设想

- **[c8]**（置信度：`low`）若未来样本中换手条件分层与行业中性化设定能稳定区分噪声型与信息型偏离，则该信号在高波动子样本中的正向表现可能具备条件性价值；当前高波动子样本IC高于低波动子样本，但整体显著性不足。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.daily_rank_autocorr` · 适用范围：条件性子样本分析 · 边界限制：子样本差异可能由样本量或偶然性导致，未通过多重检验校正。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项在全样本上的平均秩相关为正但幅度很小，NW t(10)未达到显著性门槛；分期看2023-2024为负、2025为正，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：中证500成分股，sealed_holdout全样本 · 边界限制：分期方向不一致，全样本均值受2025年单期主导，稳定性不足。
- **[c3]**（置信度：`high`）在部分控制与完整控制残差口径下，主项残差IC为正但t值均未达到显著性门槛，说明在控制风格与换手后独立预测力未被统计确认。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：中证500成分股，控制风格与换手后的残差口径 · 边界限制：残差IC点估计为正但置信度不足，不能据此认定存在独立alpha。
- **[c4]**（置信度：`high`）主项与短期反转因子存在明显负相关，与低换手因子相关性接近零且方向为负（偏向高换手），与波动、规模、动量、滚动beta的相关性均很弱；隐含换手较高。
  - 依据：`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.corr_mom_230_20`、`main.corr_rolling_beta60`、`main.implied_turnover` · 适用范围：中证500成分股，因子截面相关性 · 边界限制：相关性为线性截面相关，不能排除非线性或条件性重叠。
- **[c6]**（置信度：`high`）回测在零成本与1倍成本下超额为正，但在2倍成本下超额转负；换手率较高，成本敏感性显著。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.beta` · 适用范围：TS-CSNet_V2_biweekly_Top50_2023_2025回测 · 边界限制：回测为双周调仓Top50组合，成本假设为线性倍数，未覆盖冲击成本与容量约束。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）若主项收益主要来自短期反转暴露，则其与短期反转因子的负相关可能解释大部分预测力；在控制短期反转后残差IC虽为正但未达显著，提示独立增量有限。
  - 依据：`main.corr_ret5`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：中证500成分股，风格重叠解释 · 边界限制：仅为条件性推测，未做严格的因子剥离归因分解。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）门禁裁决为拒绝：主项平均秩相关、NW t值、分期方向一致性、部分与完整控制残差显著性、双倍成本下超额为正等多项门槛均未通过，因此该信号不具备可确认的可交易独立预测价值。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_2x` · 适用范围：整体门禁裁决 · 边界限制：结论基于当前样本窗口与设定，不能外推至其他市场或参数配置。
