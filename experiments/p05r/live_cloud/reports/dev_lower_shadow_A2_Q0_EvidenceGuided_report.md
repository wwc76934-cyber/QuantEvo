# 开发集 1：日内下影线承接结构（源自 P05-Q 主题一 / 案例 A）（P05-R E_R 结构化研究报告）

> **研究问题**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))`
- **反证表达式**：`rank(rolling_mean(safe_div(emax(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 5 / 反证 5 / 联合 5 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.48% |
| `bt.beta` | 0.80980 |
| `bt.excess_0x` | -1.57% |
| `bt.excess_1x` | -7.10% |
| `bt.excess_2x` | -12.32% |
| `bt.ir` | -0.92070 |
| `bt.sharpe` | 0.07810 |
| `bt.turnover` | 22.27870 |
| `challenge.causal_high_vol_ic` | 0.00106 |
| `challenge.causal_low_vol_ic` | 0.00164 |
| `challenge.corr_log_float_mv` | -0.05930 |
| `challenge.corr_low_turn60` | 0.05110 |
| `challenge.corr_mom_230_20` | -0.05280 |
| `challenge.corr_ret5` | -0.12850 |
| `challenge.corr_rolling_beta60` | -0.01650 |
| `challenge.corr_vol10` | 0.04730 |
| `challenge.coverage` | 0.99820 |
| `challenge.daily_rank_autocorr` | 0.78640 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 24.05000 |
| `challenge.mean_ic` | 0.00150 |
| `challenge.nw_t10` | 0.21120 |
| `main.causal_high_vol_ic` | 0.00765 |
| `main.causal_low_vol_ic` | 0.01770 |
| `main.corr_log_float_mv` | -0.01370 |
| `main.corr_low_turn60` | 0.15830 |
| `main.corr_mom_230_20` | 0.00280 |
| `main.corr_ret5` | -0.10550 |
| `main.corr_rolling_beta60` | -0.16970 |
| `main.corr_vol10` | -0.24870 |
| `main.coverage` | 0.99820 |
| `main.daily_rank_autocorr` | 0.79360 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.56400 |
| `main.full_ic` | -0.00461 |
| `main.implied_turnover` | 23.54000 |
| `main.mean_ic` | 0.01521 |
| `main.nw_t10` | 1.97600 |
| `main.partial_ic` | 0.00340 |
| `main.partial_t` | 1.02500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）个股日内下影线相对日内振幅越大，代表盘中低位承接越强、抛压被吸收，未来5个交易日更可能获得正收益，且该信息应独立于传统量价因子。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，5日预测窗口，2023-01至2025-12 · 边界限制：该假设在本样本中未获门禁支持，仅作为待检验命题保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正但未达到显著性门槛，NW t(10) 低于门禁阈值；分期看2023-2024为正且显著、2025年明显衰减。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：全样本与分期，主项信号 · 边界限制：分期结果来自同一holdout窗口，2025年样本天数较少。
- **[c3]**（置信度：`high`）在部分控制与完整控制传统量价因子后，残差IC均未达到正且显著的门槛，完整控制残差IC转负且t值为负，说明主项的正向预测在控制量价因子后不稳健。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项残差IC检验 · 边界限制：控制变量集合固定，未穷尽所有量价与微观结构因子。
- **[c4]**（置信度：`high`）回测层面，0x、1x、2x成本下超额收益均为负，且随成本上升进一步恶化；换手负担高，IR为负，程序化裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.ann_return` · 适用范围：动态中证500回测，76次调仓 · 边界限制：回测基于历史模拟，未考虑冲击成本的非线性与容量约束。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（以日内上影线结构构造）的语义方向预期为负，但观测到的平均秩相关与NW t值均不显著，语义裁决为unknown，无法据此确认主项信号具有方向性独立信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：反证语义检验 · 边界限制：反证项本身不显著，方向性证据力有限。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与低换手因子呈正相关、与波动率因子呈负相关，且日度秩自相关较高，暗示信号可能部分承载低换手/低波动风格暴露，而非纯粹的盘中承接信息。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.daily_rank_autocorr` · 适用范围：因子相关性诊断 · 边界限制：相关性不等于因果，未做风格中性化分解。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在风格中性化后重估残差IC，并检验信号在低换手/低波动分组内的增量信息，以区分风格暴露与独立承接效应。
  - 依据：`main.partial_ic`、`main.full_ic`、`main.corr_low_turn60` · 适用范围：后续研究设计 · 边界限制：需新的样本外窗口验证。
