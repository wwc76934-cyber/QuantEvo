# 动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交易的独立预测价值？请分析风格重叠、换手与真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(where(safe_div(volume, rolling_mean(volume, 60)) < 1, 1 - ts_rank(safe_div(rolling_std(hfq_close / hfq_open - 1, 5), rolling_mean(rolling_std(hfq_close / hfq_open - 1, 5), 60)), 120), 0))`
- **反证表达式**：`neutral(where(safe_div(volume, rolling_mean(volume, 60)) >= 1, 1 - ts_rank(safe_div(rolling_std(hfq_close / hfq_open - 1, 5), rolling_mean(rolling_std(hfq_close / hfq_open - 1, 5), 60)), 120), 0))`
- **回看窗口 / 最小截面 / 成员口径**：183 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.70% |
| `bt.beta` | 0.91120 |
| `bt.excess_0x` | 2.21% |
| `bt.excess_1x` | -3.41% |
| `bt.excess_2x` | -8.72% |
| `bt.ir` | -0.46710 |
| `bt.sharpe` | 0.27400 |
| `bt.turnover` | 21.74410 |
| `challenge.causal_high_vol_ic` | -0.01206 |
| `challenge.causal_low_vol_ic` | -0.00316 |
| `challenge.corr_log_float_mv` | 0.02090 |
| `challenge.corr_low_turn60` | 0.03380 |
| `challenge.corr_mom_230_20` | 0.00480 |
| `challenge.corr_ret5` | 0.04950 |
| `challenge.corr_rolling_beta60` | -0.02260 |
| `challenge.corr_vol10` | 0.01660 |
| `challenge.coverage` | 0.99320 |
| `challenge.daily_rank_autocorr` | 0.36750 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 23.05000 |
| `challenge.mean_ic` | -0.00535 |
| `challenge.nw_t10` | -1.27590 |
| `main.causal_high_vol_ic` | 0.02028 |
| `main.causal_low_vol_ic` | 0.00542 |
| `main.corr_log_float_mv` | -0.00630 |
| `main.corr_low_turn60` | -0.06250 |
| `main.corr_mom_230_20` | 0.04290 |
| `main.corr_ret5` | -0.15870 |
| `main.corr_rolling_beta60` | 0.03800 |
| `main.corr_vol10` | -0.19470 |
| `main.coverage` | 0.99320 |
| `main.daily_rank_autocorr` | 0.54770 |
| `main.days` | 716.00000 |
| `main.full_ctrl_t10` | -0.74200 |
| `main.full_ic` | -0.00312 |
| `main.implied_turnover` | 22.21000 |
| `main.mean_ic` | 0.00907 |
| `main.nw_t10` | 1.80280 |
| `main.partial_ic` | 0.00892 |
| `main.partial_t` | 1.97800 |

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

- **[c1]**（置信度：`medium`）核心假设为：中证500成分股日内收益离散度相对自身常态的压缩，仅在换手率低于自身60日均值（非拥挤）时具有正向预测力；高换手端的离散度压缩被视为拥挤交易噪声并条件置零，从而降低与低波/换手风格的重叠、减少无效换手并在费后保留正超额。
  - 依据：`main.mean_ic`、`main.partial_ic`、`challenge.mean_ic`、`bt.excess_1x` · 适用范围：中证500成分股，2023-01-09至2025-12-23样本外评估窗口 · 边界限制：该假设的交互结构在签名门禁下未获支持，主项与对照项均未通过显著性门槛。

### 条件性前提与机制设想

- **[c5]**（置信度：`medium`）若主项与低换手因子呈负相关，则按该因子定义（低换手因子取负号后的换手率），因子得分越高对应原始换手率越高，即主项实际偏向高换手暴露；若完整控制后残差IC转负，则可能表明该离散度压缩信号在剥离波动率与短期反转风格后不具独立增量信息。
  - 依据：`main.corr_low_turn60`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：样本外评估窗口 · 边界限制：此为条件性推测，未做因果识别设计，不能排除其他机制。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（低换手条件）平均秩相关为正但未达显著性门槛，NW t统计量亦未达门槛；对照项（高换手条件）平均秩相关为负且NW t为负，方向与假设中“高换手端应被置零”的预期不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：样本外评估窗口全样本 · 边界限制：仅为秩相关层面的统计观察，不构成机制因果证据。
- **[c3]**（置信度：`high`）主项分期方向不一致：2023-2024子期平均秩相关接近零且NW t接近零，2025子期为正且NW t显著为正；对照项分期方向相反，2023-2024为正、2025为负且NW t显著为负。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：2023-2024与2025两个子期 · 边界限制：分期方向不一致使全样本结论对样本区间敏感，无法确认稳定预测力。
- **[c4]**（置信度：`high`）主项在部分控制下残差IC为正且t接近门槛但未达门槛，在完整控制下残差IC转为负且t为负；风格重叠方面，主项与10日波动率、5日收益呈负相关，与低换手因子呈负相关（偏向高换手），与动量、滚动beta、流通市值相关性较弱。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_rolling_beta60`、`main.corr_log_float_mv` · 适用范围：样本外评估窗口 · 边界限制：完整控制后信号方向反转，提示信号可能被风格因子吸收或存在共线性。
- **[c6]**（置信度：`high`）交易成本与换手方面：回测隐含换手与实现换手均处于较高水平，零成本下超额为正，但在1倍与2倍交易成本下超额均转为负，IR为负、夏普为正但偏低、beta接近1；主项与对照项的日度秩自相关均处于中等水平。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe`、`bt.beta`、`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr` · 适用范围：TS-CSNet_V2双周Top50回测，2023-2025 · 边界限制：回测换手口径与实盘执行成本可能存在差异，成本假设为线性倍数近似。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）研究局限：程序化门禁裁决为拒绝，主项平均秩相关、NW t、分期方向一致性、部分与完整控制残差、1x/2x费后超额及反证显著性等门槛均未通过；因此该信号在当前设定下不具备可交易独立预测价值的证据支持，且样本外窗口仅覆盖单一市场阶段，结论外推需谨慎。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：样本外评估窗口与回测设定 · 边界限制：门禁未通过本身即为结论边界；未进行参数稳健性与多重检验校正的完整披露。
