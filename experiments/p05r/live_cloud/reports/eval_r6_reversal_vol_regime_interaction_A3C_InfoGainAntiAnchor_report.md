# 短期收益反转在高低波动个股状态下的条件有效性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，短期收盘收益反转效应是否高度依赖个股自身所处的波动率状态（即仅在温和/低波动或高波动特定状态下有效，而非全截面无条件成立）？请设计清晰的条件交互因子与无条件短期反转反证，重点检验费后双周 Top-50 可交易性及换手拖累。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`FORMULA_MISMATCH` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(negative(ret(hfq_close, 10)) * (1 - ts_rank(rolling_std(ret(hfq_close, 1), 20), 120)) * where(safe_div(amount, rolling_mean(amount, 20)) <= 2, 1, 0.5))`
- **反证表达式**：`rank(negative(ret(hfq_close, 10)))`
- **回看窗口 / 最小截面 / 成员口径**：主 140 / 反证 11 / 联合 140 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 7.40% |
| `bt.beta` | 1.01290 |
| `bt.excess_0x` | 3.83% |
| `bt.excess_1x` | -1.68% |
| `bt.excess_2x` | -6.88% |
| `bt.ir` | -0.10230 |
| `bt.sharpe` | 0.30700 |
| `bt.turnover` | 20.90550 |
| `challenge.causal_high_vol_ic` | 0.06894 |
| `challenge.causal_low_vol_ic` | -0.00384 |
| `challenge.corr_log_float_mv` | -0.08100 |
| `challenge.corr_low_turn60` | -0.09340 |
| `challenge.corr_mom_230_20` | 0.00800 |
| `challenge.corr_ret5` | -0.57360 |
| `challenge.corr_rolling_beta60` | 0.07720 |
| `challenge.corr_vol10` | -0.00460 |
| `challenge.coverage` | 0.99770 |
| `challenge.daily_rank_autocorr` | 0.79170 |
| `challenge.days` | 716.00000 |
| `challenge.implied_turnover` | 25.28000 |
| `challenge.mean_ic` | 0.01405 |
| `challenge.nw_t10` | 1.10560 |
| `main.causal_high_vol_ic` | 0.05875 |
| `main.causal_low_vol_ic` | 0.00041 |
| `main.corr_log_float_mv` | -0.07820 |
| `main.corr_low_turn60` | -0.06930 |
| `main.corr_mom_230_20` | 0.01260 |
| `main.corr_ret5` | -0.52330 |
| `main.corr_rolling_beta60` | 0.04990 |
| `main.corr_vol10` | -0.11140 |
| `main.coverage` | 0.99770 |
| `main.daily_rank_autocorr` | 0.78500 |
| `main.days` | 715.00000 |
| `main.full_ctrl_t10` | -1.13700 |
| `main.full_ic` | -0.00665 |
| `main.implied_turnover` | 23.69000 |
| `main.mean_ic` | 0.01469 |
| `main.nw_t10` | 1.32840 |
| `main.partial_ic` | 0.00400 |
| `main.partial_t` | 0.60400 |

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

- **[c1]**（置信度：`medium`）在中证500动态成分股中，短期收盘反转并非全截面无条件成立，而是集中在个股自身波动率处于温和/偏低状态时更有效；高波动状态下反转信号被噪声与流动性冲击淹没。
  - 依据：`main.mean_ic`、`main.causal_low_vol_ic`、`main.causal_high_vol_ic`、`challenge.mean_ic` · 适用范围：中证500动态成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设的方向性尚未被主项统计显著性与残差检验充分支持；低波动条件IC接近零，高波动条件IC反而更高，与假设方向存在张力。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正但未达到显著性门槛，NW t(10)低于2；分期看2023-2024与2025方向一致为正，但2023-2024段显著性弱，2025段相对更强。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项因子全样本与分期 · 边界限制：平均IC虽为正但统计显著性不足，不能据此认定因子在全样本稳定有效。
- **[c3]**（置信度：`high`）部分控制残差IC为正但t值不足2；完整控制残差IC为负且t值为负，未通过残差显著性门槛，说明主项在控制常见风格与动量/波动暴露后不具备稳健的增量信息。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项残差检验 · 边界限制：完整控制残差IC为负，提示主项信号可能被控制变量吸收或反转，不能声称其具有独立alpha。
- **[c4]**（置信度：`high`）双周Top-50组合在0x成本下超额为正，但在1x与2x交易成本下超额均为负，IR为负；换手水平较高，隐含换手与实现换手均处于高位，费后交易性不成立。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.sharpe` · 适用范围：双周Top-50回测，76次调仓 · 边界限制：换手拖累是费后超额转负的直接负担；0x超额为正不能外推为可交易性。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）无条件短期反转反证的平均IC为正但NW t(10)不足2，反证语义判定为unknown；主项相对反证的增量证据不足以排除“主项收益主要来自无条件短期反转本身而非波动率条件交互”的竞争解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10`、`challenge.corr_ret5`、`main.corr_ret5` · 适用范围：主项与无条件反转反证的增量比较 · 边界限制：反证语义为unknown且未达显著，无法据此确认或否定增量机制；主项与反证均与短期收益暴露高度相关。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与反证均与短期收益暴露高度负相关，且与低换手代理呈负相关，指向更高原始换手；主项与波动率暴露的相关为负，说明波动率条件交互并未如假设那样把信号集中到低波动状态。
  - 依据：`main.corr_ret5`、`challenge.corr_ret5`、`main.corr_low_turn60`、`challenge.corr_low_turn60`、`main.corr_vol10`、`challenge.corr_vol10` · 适用范围：暴露与换手相关性诊断 · 边界限制：相关性为全样本诊断，不能替代条件分组因果检验；负的低换手相关指向更高换手负担。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）需在严格前缀因果与统一公式口径下，重新构造连续波动率状态权重与成交额相对水平条件的交互因子，并以无条件反转反证做增量检验，重点复核1x/2x费后超额与换手拖累是否改善。
  - 依据：`main.causal_low_vol_ic`、`main.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：后续因子重构与可交易性复核 · 边界限制：当前oracle判定为公式不匹配，需先修正公式口径后再做增量与费后检验。
