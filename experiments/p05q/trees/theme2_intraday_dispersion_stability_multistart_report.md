# 主题二：日内收益离散度、偏离常态与低换手交互研究（independent_multistart_baseline · node-02）

> **研究问题**：动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交易的独立预测价值？请分析风格重叠、换手与真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-(rolling_max(hfq_close / hfq_open - 1, 5) - rolling_min(hfq_close / hfq_open - 1, 5)))`
- **反证表达式**：`rank(-rolling_std(hfq_close / hfq_open - 1, 5))`
- **回看窗口 / 最小截面 / 成员口径**：5 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.25% |
| `bt.beta` | 0.67910 |
| `bt.excess_0x` | 1.18% |
| `bt.excess_1x` | -3.82% |
| `bt.excess_2x` | -8.58% |
| `bt.ir` | -0.43320 |
| `bt.sharpe` | 0.31180 |
| `bt.turnover` | 19.51900 |
| `challenge.causal_high_vol_ic` | 0.03977 |
| `challenge.causal_low_vol_ic` | 0.06666 |
| `challenge.corr_log_float_mv` | -0.06670 |
| `challenge.corr_low_turn60` | 0.38930 |
| `challenge.corr_mom_230_20` | -0.07610 |
| `challenge.corr_ret5` | -0.14600 |
| `challenge.corr_rolling_beta60` | -0.37730 |
| `challenge.corr_vol10` | -0.75190 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.84390 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 15.78000 |
| `challenge.mean_ic` | 0.06002 |
| `challenge.nw_t10` | 4.29290 |
| `main.causal_high_vol_ic` | 0.03480 |
| `main.causal_low_vol_ic` | 0.06652 |
| `main.corr_log_float_mv` | -0.06640 |
| `main.corr_low_turn60` | 0.38370 |
| `main.corr_mom_230_20` | -0.07600 |
| `main.corr_ret5` | -0.14490 |
| `main.corr_rolling_beta60` | -0.37200 |
| `main.corr_vol10` | -0.74330 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.83160 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 3.66600 |
| `main.full_ic` | 0.01207 |
| `main.implied_turnover` | 16.01000 |
| `main.mean_ic` | 0.05869 |
| `main.nw_t10` | 4.26430 |
| `main.partial_ic` | 0.03995 |
| `main.partial_t` | 7.45100 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）独立抽样 2：5 日日内极差绝对值取负。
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
