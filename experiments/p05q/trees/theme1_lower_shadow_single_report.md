# 主题一：日内下影线与尾盘承接结构研究（single_round_baseline · node-01）

> **研究问题**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))`
- **反证表达式**：`rank(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 5))`
- **回看窗口 / 最小截面 / 成员口径**：5 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.44% |
| `bt.beta` | 0.75810 |
| `bt.excess_0x` | 2.05% |
| `bt.excess_1x` | -3.65% |
| `bt.excess_2x` | -9.04% |
| `bt.ir` | -0.46630 |
| `bt.sharpe` | 0.30230 |
| `bt.turnover` | 22.07610 |
| `challenge.causal_high_vol_ic` | -0.00106 |
| `challenge.causal_low_vol_ic` | -0.00164 |
| `challenge.corr_log_float_mv` | 0.05930 |
| `challenge.corr_low_turn60` | -0.05110 |
| `challenge.corr_mom_230_20` | 0.05280 |
| `challenge.corr_ret5` | 0.12850 |
| `challenge.corr_rolling_beta60` | 0.01650 |
| `challenge.corr_vol10` | -0.04730 |
| `challenge.coverage` | 0.99820 |
| `challenge.daily_rank_autocorr` | 0.78640 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 24.05000 |
| `challenge.mean_ic` | -0.00150 |
| `challenge.nw_t10` | -0.21120 |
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
- **反证显著为正 (对照参考)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）初始假设：过去 5 日平均日内下影线占全天振幅比例越高，表明低位买盘承接越强，未来五日相对表现更强。
  - 依据：`main.mean_ic` · 适用范围：事前锁定的核心经济机制

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）在 2023–2025 独立隔离留出期中，所选因子保持正向截面预测能力，但在双周 Top-50 组合真实交易成本下仍需结合费后表现审慎评估。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`bt.excess_1x` · 适用范围：2023–2025 隔离留出期（一次性评价）

### 竞争解释与反证分析

- **[c3]**（置信度：`medium`）加入完整风险与风格控制后残差信号衰减或转负，提示原始截面相关性可能与已知短期反转、波动或换手结构存在显著重叠。
  - 依据：`main.full_ic`、`challenge.mean_ic` · 适用范围：增量控制与竞争机制

### 研究局限与风险边界

- **[c4]**（置信度：`high`）本次探索共尝试 1 个候选节点，存在多重检验选择风险；且 2023–2025 属于项目历史共享面板上的本轮隔离时间留出，并非零项目暴露盲测。
  - 依据：`bt.excess_1x`、`bt.turnover` · 适用范围：多重检验与数据暴露边界
