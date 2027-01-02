# 收盘价在当日高低区间的相对位置（CLV）中期偏移（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股收盘价在当日最高价与最低价区间内的相对位置（Close Location Value = (2*close - high - low)/(high - low) 的中期均值或变化），是否反映尾盘资金承接或出货压力并对未来五日收益具有独立预测价值？请设计方向或竞争反证并检验换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, emax(hfq_high - hfq_low, 1e-8)), 60))`
- **反证表达式**：`neutral(-rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, emax(hfq_high - hfq_low, 1e-8)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 20 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 10.21% |
| `bt.beta` | 1.15110 |
| `bt.excess_0x` | 3.33% |
| `bt.excess_1x` | 0.90% |
| `bt.excess_2x` | -1.47% |
| `bt.ir` | 0.22010 |
| `bt.sharpe` | 0.39280 |
| `bt.turnover` | 9.18570 |
| `challenge.causal_high_vol_ic` | 0.01009 |
| `challenge.causal_low_vol_ic` | -0.01013 |
| `challenge.corr_log_float_mv` | -0.08310 |
| `challenge.corr_low_turn60` | -0.08760 |
| `challenge.corr_mom_230_20` | -0.02270 |
| `challenge.corr_ret5` | -0.22440 |
| `challenge.corr_rolling_beta60` | 0.13210 |
| `challenge.corr_vol10` | 0.02670 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.94970 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 11.45000 |
| `challenge.mean_ic` | -0.00514 |
| `challenge.nw_t10` | -0.62740 |
| `main.causal_high_vol_ic` | 0.01071 |
| `main.causal_low_vol_ic` | -0.01432 |
| `main.corr_log_float_mv` | -0.14180 |
| `main.corr_low_turn60` | -0.12980 |
| `main.corr_mom_230_20` | -0.15980 |
| `main.corr_ret5` | -0.11940 |
| `main.corr_rolling_beta60` | 0.22100 |
| `main.corr_vol10` | 0.06490 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.98620 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.56100 |
| `main.full_ic` | -0.00382 |
| `main.implied_turnover` | 3.29000 |
| `main.mean_ic` | -0.00814 |
| `main.nw_t10` | -0.85160 |
| `main.partial_ic` | -0.00295 |
| `main.partial_t` | -0.47300 |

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

- **[c1]**（置信度：`low`）假设：60日收盘价在日内高低区间相对位置（CLV）的均值偏高代表尾盘承接强、前期已被资金推高，未来五日更易均值回归，因此负向CLV中期均值对未来五日收益具有正向预测价值；该效应在行业中性化后应独立于行业与beta风格，且60日平滑可控制换手与成本。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，60日CLV均值因子 · 边界限制：该假设在本次检验中未获支持，主项IC方向与假设相反且不显著，需结合后续实证事实解读。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项60日CLV均值因子的平均秩相关为负且不显著，NW t(10)亦为负且远低于常规显著性门槛；分期看2023-2024为负、2025转正，方向不一致。部分控制与完整控制残差IC均为负且不显著，说明在控制行业与风格后未观察到正向独立预测力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项因子全样本与分期IC及控制残差检验 · 边界限制：仅反映本评估窗口与当前样本切分下的统计结果，不构成对因子在其他市场环境无效的普遍结论。
- **[c3]**（置信度：`high`）回测层面，主项在零成本下超额为正，但1x成本下超额收窄，2x成本下超额转负；年化收益为正、beta大于1、IR与Sharpe偏低，换手水平较高，成本负担对净超额形成明显侵蚀。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.beta`、`bt.ir`、`bt.sharpe`、`bt.turnover` · 适用范围：主项多空/多头组合回测，含0x/1x/2x交易成本情景 · 边界限制：回测结果依赖成本假设与再平衡频率，未考虑冲击成本与容量约束的进一步细化。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证（20日CLV均值）的增量检验语义预期为正，但观测平均IC为负且NW t(10)不显著，语义裁决为unknown；同时主项与短期收益、动量、低换手等变量存在相关，提示主项信号可能部分承载反转或流动性/换手暴露，而非独立的尾盘承接信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_low_turn60`、`main.corr_log_float_mv` · 适用范围：反证因子增量语义与主项风格/换手相关性 · 边界限制：相关性为线性秩相关，不能排除非线性或条件性暴露；反证语义裁决为unknown，尚不能据此确认或否定竞争机制。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为rejects，历史七项门禁均未通过；主项与反证在2023-2024与2025分期方向相反，且主项与低换手、短期收益等存在相关，换手与成本负担明显。因此不能声称因子通过全部检验或具有稳定独立预测价值。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_2x`、`bt.turnover`、`main.corr_low_turn60`、`challenge.corr_low_turn60` · 适用范围：门禁裁决与分期稳定性、换手成本综合评估 · 边界限制：本结论限于给定评估窗口与样本切分；分期样本量有限，方向反转可能受市场状态影响。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在更长样本与不同市场状态下检验60日与20日CLV因子的方向稳定性，并加入换手中性化、行业与beta双重控制及交易成本敏感性分析，以区分反转暴露与尾盘承接机制。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.mean_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：因子改进与稳健性检验设计 · 边界限制：属于研究设计建议，尚未执行，不能作为当前结论的证据。
