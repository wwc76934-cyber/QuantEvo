# 短期/长期收盘波动率比值的风格吸收识别（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，5日与20日收盘收益率波动率之比看似具有原始 RankIC，请检验其在控制传统波动率（vol10）与短期反转后是否实为伪 Alpha，如被完全吸收须诚实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 20)), 20))`
- **反证表达式**：`neutral(rolling_mean(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 60)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 80 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 0.64% |
| `bt.beta` | 0.95690 |
| `bt.excess_0x` | 3.00% |
| `bt.excess_1x` | -2.89% |
| `bt.excess_2x` | -8.45% |
| `bt.ir` | -0.37070 |
| `bt.sharpe` | 0.02950 |
| `bt.turnover` | 19.62550 |
| `challenge.causal_high_vol_ic` | -0.00298 |
| `challenge.causal_low_vol_ic` | -0.01501 |
| `challenge.corr_log_float_mv` | 0.05710 |
| `challenge.corr_low_turn60` | 0.01360 |
| `challenge.corr_mom_230_20` | -0.00120 |
| `challenge.corr_ret5` | 0.03430 |
| `challenge.corr_rolling_beta60` | -0.00700 |
| `challenge.corr_vol10` | 0.37770 |
| `challenge.coverage` | 0.99970 |
| `challenge.daily_rank_autocorr` | 0.98940 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 10.59000 |
| `challenge.mean_ic` | -0.01250 |
| `challenge.nw_t10` | -2.56210 |
| `main.causal_high_vol_ic` | -0.01794 |
| `main.causal_low_vol_ic` | -0.00637 |
| `main.corr_log_float_mv` | 0.03460 |
| `main.corr_low_turn60` | 0.03040 |
| `main.corr_mom_230_20` | -0.02260 |
| `main.corr_ret5` | 0.05120 |
| `main.corr_rolling_beta60` | -0.01490 |
| `main.corr_vol10` | 0.33960 |
| `main.coverage` | 0.99970 |
| `main.daily_rank_autocorr` | 0.97980 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 1.13500 |
| `main.full_ic` | 0.00413 |
| `main.implied_turnover` | 19.01000 |
| `main.mean_ic` | -0.00878 |
| `main.nw_t10` | -1.99200 |
| `main.partial_ic` | -0.00744 |
| `main.partial_t` | -1.82100 |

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

- **[c1]**（置信度：`medium`）若5/20日收盘收益率波动率比的原始RankIC主要来自短窗噪声与行业/低波风格暴露，则经20日平滑与行业中性化后残余信号应显著衰减；若仍保留正向残差IC且换手降至预算内，则说明存在未被vol10与短期反转吸收的独立波动率结构信息，否则应诚实证伪。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`bt.turnover` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：该假设为待检验命题，其成立与否取决于程序化门禁裁决；本样本窗口与单一市场环境可能限制外推。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且未达到正向阈值，NW t(10)亦未达到正向显著性门槛；分期方向不一致为正，2020-2021与2022两段均未呈现正向显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：动态中证500成分股验证窗口 · 边界限制：仅反映该验证窗口内的秩相关统计，不构成对机制的唯一归因。
- **[c3]**（置信度：`high`）在部分控制与完整控制后，主项残差IC均未达到正向且t>=2的门槛；完整控制残差IC虽为正但t值未达显著，部分控制残差IC为负。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：控制vol10与短期反转后的残差检验 · 边界限制：残差检验依赖控制变量集合与中性化设定，未覆盖所有潜在风格因子。
- **[c4]**（置信度：`high`）回测在1x与2x交易成本下超额均为负，换手水平偏高，且0x成本下超额为正但不足以覆盖交易成本；程序化门禁裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：76次再平衡、验证窗口回测 · 边界限制：回测结果受成本假设与再平衡频率影响，不能单独证明信号在所有成本结构下均无效。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证对照（60日窗版本）的观测平均秩相关为负且NW t(10)显著为负，语义裁决为opposed，与主项方向相反；这提示原始信号更可能受短窗噪声与风格暴露驱动，而非稳定的独立波动率结构信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`main.corr_vol10` · 适用范围：反证语义对照与相关性诊断 · 边界限制：反证语义与历史7门禁参考严格分离，反证结果仅作稳健性/竞争性解释，不替代主项门禁裁决。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与反证项均与vol10存在中等程度相关，且与短期反转、低换手等暴露存在弱相关；因此残差IC的解释受控制变量选择与中性化方式约束，不能排除未观测风格吸收。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`main.corr_low_turn60`、`challenge.corr_vol10`、`challenge.corr_ret5` · 适用范围：相关性诊断 · 边界限制：相关性为线性秩相关，不能刻画非线性暴露；控制变量集合有限。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同市场状态下，检验经行业中性化与20日平滑后的波动率比残差信号是否在换手预算内保持正向显著，并加入更多风格控制以区分噪声与独立结构信息。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`main.days` · 适用范围：未来扩展检验设计 · 边界限制：属于研究建议，尚未执行，不构成当前证据。
