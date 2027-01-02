# 动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low) - rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20), rolling_std(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20)))`
- **反证表达式**：`rank(safe_div(hfq_high - hfq_low, lag(hfq_close, 1)) * turn)`
- **回看窗口 / 最小截面 / 成员口径**：20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.94% |
| `bt.beta` | 0.87050 |
| `bt.excess_0x` | 1.69% |
| `bt.excess_1x` | -4.10% |
| `bt.excess_2x` | -9.56% |
| `bt.ir` | -0.53360 |
| `bt.sharpe` | 0.24500 |
| `bt.turnover` | 22.44820 |
| `challenge.causal_high_vol_ic` | -0.02588 |
| `challenge.causal_low_vol_ic` | -0.07416 |
| `challenge.corr_log_float_mv` | -0.01400 |
| `challenge.corr_low_turn60` | -0.72050 |
| `challenge.corr_mom_230_20` | 0.07660 |
| `challenge.corr_ret5` | 0.13860 |
| `challenge.corr_rolling_beta60` | 0.44890 |
| `challenge.corr_vol10` | 0.64500 |
| `challenge.coverage` | 0.99320 |
| `challenge.daily_rank_autocorr` | 0.78170 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 8.98000 |
| `challenge.mean_ic` | -0.06224 |
| `challenge.nw_t10` | -3.85550 |
| `main.causal_high_vol_ic` | 0.00133 |
| `main.causal_low_vol_ic` | 0.00299 |
| `main.corr_log_float_mv` | -0.00190 |
| `main.corr_low_turn60` | -0.00140 |
| `main.corr_mom_230_20` | 0.00100 |
| `main.corr_ret5` | -0.02730 |
| `main.corr_rolling_beta60` | -0.00050 |
| `main.corr_vol10` | -0.02230 |
| `main.coverage` | 0.99320 |
| `main.daily_rank_autocorr` | -0.00640 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.33800 |
| `main.full_ic` | 0.00069 |
| `main.implied_turnover` | 25.63000 |
| `main.mean_ic` | 0.00258 |
| `main.nw_t10` | 0.68670 |
| `main.partial_ic` | 0.00268 |
| `main.partial_t` | 1.26700 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）核心假设：下影线占振幅比例相对自身近20日常态的偏离越大，代表盘中低位承接越强，未来5个交易日收益越高，且在剔除当日振幅与换手率后仍具独立预测力、费后为正。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic`、`bt.excess_1x` · 适用范围：中证500成分股，2023-01-09至2025-12-23封存样本 · 边界限制：该假设在本次检验中未获支持：主项平均秩相关与NW t均未达门禁，部分/完整控制残差IC不显著，1x与2x成本下超额为负。

### 条件性前提与机制设想

- **[c4]**（置信度：`medium`）若下影线偏离确实捕捉低位承接，则应在控制振幅与换手后仍保留正残差IC；但本次部分控制与完整控制残差IC的t值均未达门禁，且对照项显著为负，故该机制在本样本中未获支持，可能被振幅×换手类量价结构所覆盖。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：中证500成分股，2023-01-09至2025-12-23封存样本 · 边界限制：为条件性推测，未做机制分解；对照项显著为负仅提示方向相反的量价结构存在，不构成唯一机制证明。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项在封存样本上的平均秩相关为正但幅度很小，NW t(10)未达显著，两个子期方向均为正；部分控制与完整控制残差IC为正但t值均未达门禁，程序化裁决为rejects。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：中证500成分股，2023-01-09至2025-12-23封存样本 · 边界限制：仅描述统计方向与显著性，不构成因果机制证据；分期方向一致但强度弱。
- **[c3]**（置信度：`high`）主项与换手率、波动、动量、规模、滚动贝塔等传统量价因子的秩相关均接近零，日度秩自相关接近零、隐含换手较高；对照项（振幅×换手）平均秩相关显著为负且与波动、低换手因子高度相关。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.corr_rolling_beta60`、`main.daily_rank_autocorr`、`main.implied_turnover`、`challenge.mean_ic`、`challenge.corr_vol10`、`challenge.corr_low_turn60` · 适用范围：中证500成分股，2023-01-09至2025-12-23封存样本 · 边界限制：相关性接近零仅说明线性秩相关弱，不能排除非线性或条件依赖。
- **[c5]**（置信度：`high`）回测在0x成本下超额为正，但1x与2x成本下超额均为负，IR为负、换手较高，费后收益不成立。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.turnover`、`bt.sharpe`、`bt.beta` · 适用范围：TS-CSNet_V2双周Top50回测，2023-2025 · 边界限制：回测为特定组合构建与成本假设下的结果，换手高导致成本敏感。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）研究局限：主项信号强度弱且不显著，分期强度衰减，覆盖与样本期有限，且未做非线性与行业中性化检验；程序化裁决为rejects，不能声称假设成立或全部门禁通过。
  - 依据：`main.days`、`main.coverage`、`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_2x` · 适用范围：中证500成分股，2023-01-09至2025-12-23封存样本 · 边界限制：结论受样本期与因子构造影响，需在更长样本与更多中性化设定下复核。
