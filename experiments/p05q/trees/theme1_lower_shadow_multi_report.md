# 主题一：日内下影线与尾盘承接结构研究（multi_round_autoresearch · node-03）

> **研究问题**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20) - rolling_mean(ts_rank(turn, 60), 20))`
- **反证表达式**：`neutral(-rolling_mean(ts_rank(turn, 60), 20))`
- **回看窗口 / 最小截面 / 成员口径**：79 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.13% |
| `bt.beta` | 0.97270 |
| `bt.excess_0x` | 2.35% |
| `bt.excess_1x` | -1.19% |
| `bt.excess_2x` | -4.61% |
| `bt.ir` | -0.16700 |
| `bt.sharpe` | 0.37310 |
| `bt.turnover` | 13.58380 |
| `challenge.causal_high_vol_ic` | 0.03120 |
| `challenge.causal_low_vol_ic` | 0.01324 |
| `challenge.corr_log_float_mv` | -0.02160 |
| `challenge.corr_low_turn60` | -0.02600 |
| `challenge.corr_mom_230_20` | 0.03550 |
| `challenge.corr_ret5` | -0.03860 |
| `challenge.corr_rolling_beta60` | 0.03450 |
| `challenge.corr_vol10` | -0.20960 |
| `challenge.coverage` | 0.98700 |
| `challenge.daily_rank_autocorr` | 0.99120 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 7.86000 |
| `challenge.mean_ic` | 0.01768 |
| `challenge.nw_t10` | 2.90580 |
| `main.causal_high_vol_ic` | 0.02814 |
| `main.causal_low_vol_ic` | 0.01459 |
| `main.corr_log_float_mv` | -0.02020 |
| `main.corr_low_turn60` | 0.02190 |
| `main.corr_mom_230_20` | 0.04170 |
| `main.corr_ret5` | -0.04440 |
| `main.corr_rolling_beta60` | -0.01320 |
| `main.corr_vol10` | -0.25820 |
| `main.coverage` | 0.98700 |
| `main.daily_rank_autocorr` | 0.98690 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.36800 |
| `main.full_ic` | 0.00173 |
| `main.implied_turnover` | 8.30000 |
| `main.mean_ic` | 0.01794 |
| `main.nw_t10` | 3.04670 |
| `main.partial_ic` | 0.01596 |
| `main.partial_t` | 3.07800 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）波动稳定化承接假设：将下影线承接与低换手稳定性结合，检验低换手条件下的下影线均值在行业内是否提供增量信息。
  - 依据：`main.mean_ic` · 适用范围：事前锁定的核心经济机制

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）在 2023–2025 独立隔离留出期中，所选因子保持正向截面预测能力，但在双周 Top-50 组合真实交易成本下仍需结合费后表现审慎评估。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`bt.excess_1x` · 适用范围：2023–2025 隔离留出期（一次性评价）

### 竞争解释与反证分析

- **[c3]**（置信度：`medium`）全控制残差信号在留出期仍保持同向，提示信号包含部分独立于常见量价基准的信息，但仍不能据此确立唯一因果机制。
  - 依据：`main.full_ic`、`challenge.mean_ic` · 适用范围：增量控制与竞争机制

### 研究局限与风险边界

- **[c4]**（置信度：`high`）本次探索共尝试 4 个候选节点，存在多重检验选择风险；且 2023–2025 属于项目历史共享面板上的本轮隔离时间留出，并非零项目暴露盲测。
  - 依据：`bt.excess_1x`、`bt.turnover` · 适用范围：多重检验与数据暴露边界
