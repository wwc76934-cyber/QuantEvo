# 动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交易的独立预测价值？请分析风格重叠、换手与真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-safe_div(rolling_std(hfq_close / hfq_open - 1, 20), rolling_std(hfq_close / hfq_open - 1, 60)))`
- **反证表达式**：`neutral(-rolling_mean(hfq_close / hfq_open - 1, 20))`
- **回看窗口 / 最小截面 / 成员口径**：60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.86% |
| `bt.beta` | 0.94230 |
| `bt.excess_0x` | 3.73% |
| `bt.excess_1x` | -0.53% |
| `bt.excess_2x` | -4.61% |
| `bt.ir` | -0.08750 |
| `bt.sharpe` | 0.41890 |
| `bt.turnover` | 16.12240 |
| `challenge.causal_high_vol_ic` | 0.04446 |
| `challenge.causal_low_vol_ic` | 0.00596 |
| `challenge.corr_log_float_mv` | -0.15510 |
| `challenge.corr_low_turn60` | 0.06010 |
| `challenge.corr_mom_230_20` | -0.03510 |
| `challenge.corr_ret5` | -0.30300 |
| `challenge.corr_rolling_beta60` | 0.03090 |
| `challenge.corr_vol10` | -0.16910 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.93810 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 12.76000 |
| `challenge.mean_ic` | 0.01546 |
| `challenge.nw_t10` | 1.64130 |
| `main.causal_high_vol_ic` | 0.03379 |
| `main.causal_low_vol_ic` | 0.01301 |
| `main.corr_log_float_mv` | -0.02550 |
| `main.corr_low_turn60` | -0.02310 |
| `main.corr_mom_230_20` | 0.04250 |
| `main.corr_ret5` | -0.05520 |
| `main.corr_rolling_beta60` | 0.00870 |
| `main.corr_vol10` | -0.32960 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.94880 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.08500 |
| `main.full_ic` | -0.00040 |
| `main.implied_turnover` | 13.40000 |
| `main.mean_ic` | 0.01814 |
| `main.nw_t10` | 3.22020 |
| `main.partial_ic` | 0.01792 |
| `main.partial_t` | 3.47100 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）核心假设：个股日内收益（hfq_close/hfq_open-1）近20日横截面离散度相对自身60日常态的偏离，在行业中性化后对未来5日收益具有独立预测方向——离散度异常放大对应未来收益偏低，离散度压缩对应未来收益偏高。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，5日预测窗口 · 边界限制：该假设的独立预测性仅在部分控制下成立，完整控制后不成立，且未通过交易成本门禁。

### 条件性前提与机制设想

- **[c4]**（置信度：`medium`）若主项预测力主要来源于波动率风格暴露，则在高波动分组中IC应显著高于低波动分组；实际高波动组IC明显高于低波动组，提示信号可能部分由波动率相关机制驱动，而非纯粹的日内分歧独立信息。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.corr_vol10` · 适用范围：波动率分层条件检验 · 边界限制：分层IC差异仅提示条件性关联，不能确证波动率是唯一驱动机制。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项在样本内呈正向预测：平均秩相关为正且NW t统计量超过2，两个子期方向一致为正，部分控制残差IC为正且t超过2；但完整控制残差IC转为接近零且为负、t不显著，对应门禁未通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本与分期统计 · 边界限制：完整控制后信号消失，说明预测力与所控风格高度重叠。
- **[c3]**（置信度：`high`）主项与10日波动率呈明显负相关，与低换手因子相关性接近零且略偏负（即略偏向高换手），与5日收益、动量、流通市值、滚动beta的相关性均较弱；反证项（20日日内收益均值）平均秩相关为正但NW t未达显著门槛，且与5日收益呈较强负相关。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.corr_rolling_beta60`、`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5` · 适用范围：因子横截面相关结构与反证对照 · 边界限制：相关性为全样本静态刻画，未区分分期稳定性。
- **[c5]**（置信度：`high`）交易可行性受限：日度秩自相关较高、隐含换手偏高，回测换手亦高；零成本下超额为正，但1倍与2倍交易成本下超额均转为负，对应成本门禁未通过，程序裁决为rejects。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe` · 适用范围：TS-CSNet_V2双周Top50回测，2023-2025 · 边界限制：回测为特定组合构建与调仓频率设定，结论受实现方式影响。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）研究局限：样本仅覆盖单一指数与有限区间，分期信号强度存在明显差异（2023-2024子期弱于2025），分期稳定性不足；完整控制后信号不显著且成本后超额为负，因此不能支持该因子具备可交易的独立预测价值。
  - 依据：`main.days`、`main.coverage`、`main.full_ic`、`bt.excess_1x` · 适用范围：全研究结论边界 · 边界限制：未覆盖其他指数、更长周期与其他成本假设。
