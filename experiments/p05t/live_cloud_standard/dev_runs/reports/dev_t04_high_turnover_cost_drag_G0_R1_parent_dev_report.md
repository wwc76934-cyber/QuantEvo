# 短周期换手激增信号的交易成本归因（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，极短期换手率冲击（5日均换手/60日均换手）在 0x 毛超额与 1x/2x 双周实盘成本之间存在多大成本拖累？请检验平滑结构能否在保留信号的同时实质压降换手率。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`cs_zscore(safe_div(rolling_mean(safe_div(rolling_mean(turn, 5), rolling_mean(turn, 60)), 40), rolling_std(turn, 60)))`
- **反证表达式**：`cs_zscore(rolling_mean(safe_div(rolling_mean(turn, 5), rolling_mean(turn, 60)), 40))`
- **回看窗口 / 最小截面 / 成员口径**：主 99 / 反证 99 / 联合 99 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 9.70% |
| `bt.beta` | 0.65950 |
| `bt.excess_0x` | 7.25% |
| `bt.excess_1x` | 5.85% |
| `bt.excess_2x` | 4.48% |
| `bt.ir` | 0.40580 |
| `bt.sharpe` | 0.57170 |
| `bt.turnover` | 4.41230 |
| `challenge.causal_high_vol_ic` | -0.02481 |
| `challenge.causal_low_vol_ic` | -0.03004 |
| `challenge.corr_log_float_mv` | 0.03220 |
| `challenge.corr_low_turn60` | -0.08230 |
| `challenge.corr_mom_230_20` | -0.00530 |
| `challenge.corr_ret5` | -0.00280 |
| `challenge.corr_rolling_beta60` | -0.00360 |
| `challenge.corr_vol10` | 0.28140 |
| `challenge.coverage` | 0.97280 |
| `challenge.daily_rank_autocorr` | 0.99730 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 4.35000 |
| `challenge.mean_ic` | -0.02895 |
| `challenge.nw_t10` | -2.90950 |
| `main.causal_high_vol_ic` | 0.05435 |
| `main.causal_low_vol_ic` | 0.04520 |
| `main.corr_log_float_mv` | 0.09270 |
| `main.corr_low_turn60` | 0.91220 |
| `main.corr_mom_230_20` | -0.17150 |
| `main.corr_ret5` | 0.01750 |
| `main.corr_rolling_beta60` | -0.45400 |
| `main.corr_vol10` | -0.39380 |
| `main.coverage` | 0.97280 |
| `main.daily_rank_autocorr` | 0.99780 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 2.62200 |
| `main.full_ic` | 0.01262 |
| `main.implied_turnover` | 1.23000 |
| `main.mean_ic` | 0.04711 |
| `main.nw_t10` | 4.18610 |
| `main.partial_ic` | 0.03827 |
| `main.partial_t` | 5.96900 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）极短期换手率冲击（5日均换手/60日均换手）经40日平滑与波动率标准化后，其超额收益可能部分来自高波动状态暴露；平滑结构有望在保留信号的同时把换手率压降至8x以下，使0x毛超额在1x双周成本后仍为正，且全控制残差IC不因平滑而消失。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_0x`、`bt.excess_1x`、`bt.turnover`、`main.implied_turnover` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：该假设为待检验命题，需以实际回测与残差IC结果为准；平滑后换手率与成本后超额的关系尚需在样本外确认。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在验证窗口内平均秩相关为正且NW t统计量显著，分期方向一致为正；在部分控制与完整控制后残差IC仍为正且t统计量达到显著水平，说明信号在控制常见风格暴露后仍保留增量信息。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：残差IC为正仅表明控制变量后仍存在统计关联，不构成对收益来源的因果识别。
- **[c3]**（置信度：`high`）主项组合在0x毛超额、1x与2x双周交易成本下超额均为正，且随成本倍数上升而递减；组合换手率与隐含换手率均处于较低水平，明显低于8x的压降目标。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：动态中证500成分股，双周调仓，验证窗口2020-01-16至2022-12-21 · 边界限制：成本后超额为正依赖给定的双周成本假设与样本窗口，未覆盖更高成本倍数或更长持有期情形。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证对照（未做波动率标准化的平滑版本）在验证窗口内平均秩相关为负且NW t统计量为负，与主项方向相反，构成对“平滑本身即可保留信号”这一解释的反证；主项与反证在波动率标准化处理上的差异，提示波动率标准化可能是主项信号方向与显著性的关键条件，而非单纯平滑带来的结果。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10`、`challenge.corr_vol10`、`main.corr_vol10` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：反证语义判定为opposed，仅说明该对照未复现主项方向，不能据此唯一归因于波动率标准化；两者表达式差异还包含其他处理细节。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁中反证对照项未通过；因此不能声称全部检验通过，主项结论应限定在已验证的主项与成本后超额范围内，反证对照的负向结果需作为稳健性风险保留。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.full_ic`、`bt.excess_1x` · 适用范围：本次E_T-1.0评估整体裁决 · 边界限制：门禁裁决为程序自动生成，反证项语义与历史七项门禁参考相互独立，解读时不应混用。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应在样本外与不同成本倍数下检验平滑结构对换手率的压降是否稳定，并检验波动率标准化与40日平滑各自对残差IC与成本后超额的边际贡献，以区分平滑效应与波动率标准化效应。
  - 依据：`main.implied_turnover`、`bt.turnover`、`main.full_ic`、`bt.excess_2x` · 适用范围：动态中证500成分股，样本外与参数敏感性检验 · 边界限制：需新增未在本次评估中提供的样本外数据与分解实验，当前证据不足以完成该检验。
