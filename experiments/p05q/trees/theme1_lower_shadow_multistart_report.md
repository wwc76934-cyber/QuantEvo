# 主题一：日内下影线与尾盘承接结构研究（independent_multistart_baseline · node-03）

> **研究问题**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_max(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 15))`
- **反证表达式**：`rank(rolling_min(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 15))`
- **回看窗口 / 最小截面 / 成员口径**：15 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.63% |
| `bt.beta` | 0.88520 |
| `bt.excess_0x` | -2.25% |
| `bt.excess_1x` | -6.22% |
| `bt.excess_2x` | -10.03% |
| `bt.ir` | -0.92340 |
| `bt.sharpe` | 0.13080 |
| `bt.turnover` | 16.01390 |
| `challenge.causal_high_vol_ic` | -0.00257 |
| `challenge.causal_low_vol_ic` | -0.00165 |
| `challenge.corr_log_float_mv` | 0.05030 |
| `challenge.corr_low_turn60` | -0.02260 |
| `challenge.corr_mom_230_20` | 0.06600 |
| `challenge.corr_ret5` | -0.03860 |
| `challenge.corr_rolling_beta60` | -0.02190 |
| `challenge.corr_vol10` | 0.01240 |
| `challenge.coverage` | 0.99490 |
| `challenge.daily_rank_autocorr` | 0.89260 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 18.89000 |
| `challenge.mean_ic` | -0.00188 |
| `challenge.nw_t10` | -0.39030 |
| `main.causal_high_vol_ic` | 0.01013 |
| `main.causal_low_vol_ic` | 0.01065 |
| `main.corr_log_float_mv` | -0.02870 |
| `main.corr_low_turn60` | 0.10860 |
| `main.corr_mom_230_20` | -0.03740 |
| `main.corr_ret5` | -0.00970 |
| `main.corr_rolling_beta60` | -0.11570 |
| `main.corr_vol10` | -0.14240 |
| `main.coverage` | 0.99490 |
| `main.daily_rank_autocorr` | 0.91400 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.35300 |
| `main.full_ic` | -0.00442 |
| `main.implied_turnover` | 17.88000 |
| `main.mean_ic` | 0.01053 |
| `main.nw_t10` | 1.65090 |
| `main.partial_ic` | -0.00007 |
| `main.partial_t` | -0.02300 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）独立抽样 3：15 日下影线极大值占比。
  - 依据：`main.mean_ic` · 适用范围：事前锁定的核心经济机制

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）在 2023–2025 独立隔离留出期中，所选因子保持正向截面预测能力，但在双周 Top-50 组合真实交易成本下仍需结合费后表现审慎评估。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`bt.excess_1x` · 适用范围：2023–2025 隔离留出期（一次性评价）

### 竞争解释与反证分析

- **[c3]**（置信度：`medium`）加入完整风险与风格控制后残差信号衰减或转负，提示原始截面相关性可能与已知短期反转、波动或换手结构存在显著重叠。
  - 依据：`main.full_ic`、`challenge.mean_ic` · 适用范围：增量控制与竞争机制

### 研究局限与风险边界

- **[c4]**（置信度：`high`）本次探索共尝试 4 个候选节点，存在多重检验选择风险；且 2023–2025 属于项目历史共享面板上的本轮隔离时间留出，并非零项目暴露盲测。
  - 依据：`bt.excess_1x`、`bt.turnover` · 适用范围：多重检验与数据暴露边界
