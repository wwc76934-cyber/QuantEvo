# 日内开收盘收益反转信号的衰减半衰期与换手成本平衡（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，日内收益率（close/open - 1）的短期滚动均值通常伴随极高换手率。请研究不同平滑周期下 0x→1x 交易成本拖累的变化规律，判断其毛超额是否足以覆盖双周调仓摩擦，若不能覆盖须如实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(hfq_close / hfq_open - 1, 20), rolling_std(hfq_close / hfq_open - 1, 20)))`
- **反证表达式**：`rank(rolling_mean(hfq_close / hfq_open - 1, 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 5 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -3.70% |
| `bt.beta` | 0.89920 |
| `bt.excess_0x` | -8.00% |
| `bt.excess_1x` | -11.83% |
| `bt.excess_2x` | -15.51% |
| `bt.ir` | -1.03950 |
| `bt.sharpe` | -0.16420 |
| `bt.turnover` | 16.33000 |
| `challenge.causal_high_vol_ic` | -0.07203 |
| `challenge.causal_low_vol_ic` | -0.00101 |
| `challenge.corr_log_float_mv` | 0.09130 |
| `challenge.corr_low_turn60` | -0.02260 |
| `challenge.corr_mom_230_20` | 0.02230 |
| `challenge.corr_ret5` | 0.90090 |
| `challenge.corr_rolling_beta60` | 0.00270 |
| `challenge.corr_vol10` | 0.09740 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.76280 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.01000 |
| `challenge.mean_ic` | -0.01854 |
| `challenge.nw_t10` | -1.71510 |
| `main.causal_high_vol_ic` | -0.06984 |
| `main.causal_low_vol_ic` | -0.00784 |
| `main.corr_log_float_mv` | 0.17370 |
| `main.corr_low_turn60` | -0.09230 |
| `main.corr_mom_230_20` | 0.03630 |
| `main.corr_ret5` | 0.37800 |
| `main.corr_rolling_beta60` | 0.00910 |
| `main.corr_vol10` | 0.23340 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93860 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.16500 |
| `main.full_ic` | -0.00114 |
| `main.implied_turnover` | 13.12000 |
| `main.mean_ic` | -0.02315 |
| `main.nw_t10` | -1.92030 |
| `main.partial_ic` | -0.01481 |
| `main.partial_t` | -1.92200 |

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

- **[c1]**（置信度：`medium`）日内收益（close/open-1）的短期滚动均值在动态中证500成分股中可能具有正向选股信息，但换手率随平滑周期缩短而上升；若将平滑周期拉长至约10–20日并做波动率归一化，可能在保留部分毛超额的同时降低换手，使双周调仓下净超额为正。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_0x`、`bt.excess_1x`、`bt.turnover`、`main.implied_turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，双周调仓 · 边界限制：该假设在本次评估中未获支持；平滑周期与波动率归一化的具体参数组合未做穷举扫描。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（20日滚动均值经20日滚动标准差归一化后排序）的平均秩相关为负，且Newey-West t统计量未达到正向显著性门槛；分期看两个子区间方向均为负。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：主项信号，全样本与分期 · 边界限制：仅反映主项构造下的秩相关，不排除其他平滑或归一化方式。
- **[c3]**（置信度：`high`）在加入完整控制变量后，主项残差IC为负且其t统计量不显著；部分控制残差IC同样为负。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号，控制残差检验 · 边界限制：控制变量集合固定，未检验其他潜在混杂因子。
- **[c4]**（置信度：`high`）主项在0x、1x、2x交易成本下的超额收益均为负，且换手率处于较高水平；0x到1x的成本拖累方向为负向扩大。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项信号，双周调仓回测 · 边界限制：回测边界受物理截断约束，未覆盖2025-12-31之后。
- **[c5]**（置信度：`high`）挑战项（5日滚动均值排序）的平均秩相关为负且t统计量不显著，其换手率高于主项；反证语义判定为unknown，未提供正向稳健性支持。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.implied_turnover`、`challenge.daily_rank_autocorr` · 适用范围：挑战项信号，全样本 · 边界限制：反证语义与历史七门参考严格分离，不替代主项门禁裁决。

### 竞争解释与反证分析

- **[c6]**（置信度：`medium`）主项与挑战项的负向表现可能源于日内收益滚动均值与短期反转/高波动暴露的共线：主项与波动率类因子及短期收益因子存在正相关，且高波动分组IC为负，提示信号可能主要承载波动率或反转暴露而非独立选股信息。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.corr_ret5`、`challenge.causal_high_vol_ic` · 适用范围：主项与挑战项，因子相关性诊断 · 边界限制：相关性为诊断性证据，不能单独确立因果机制；未做正式正交化分解。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过；因此不能声称该信号在双周调仓下净超额为正，也不能声称平滑周期拉长可保留毛超额。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：整体研究结论 · 边界限制：裁决基于固定评估窗口与固定构造，结论外推需谨慎。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）后续可在10–20日平滑周期与波动率归一化的参数网格上系统扫描，并检验与短期反转、波动率因子的正交化后残差IC，以区分信号是否具备独立增量信息。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`main.partial_ic`、`main.full_ic` · 适用范围：后续研究设计 · 边界限制：需在独立样本外窗口验证，避免对当前评估窗口过拟合。
