# 隔夜跳空收益率反转检验（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股短期隔夜跳空收益率（open(t)/close(t-1)-1 的滚动均值）是否对未来五日超额收益具有独立预测能力？请控制传统风格并检验双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20), rolling_std(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20)))`
- **反证表达式**：`rank(rolling_mean(safe_div(hfq_close, hfq_open) - 1, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 20 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.79% |
| `bt.beta` | 0.93370 |
| `bt.excess_0x` | 0.13% |
| `bt.excess_1x` | -4.27% |
| `bt.excess_2x` | -8.48% |
| `bt.ir` | -0.51820 |
| `bt.sharpe` | -0.03720 |
| `bt.turnover` | 15.07250 |
| `challenge.causal_high_vol_ic` | -0.02251 |
| `challenge.causal_low_vol_ic` | -0.02147 |
| `challenge.corr_log_float_mv` | 0.13330 |
| `challenge.corr_low_turn60` | -0.09460 |
| `challenge.corr_mom_230_20` | 0.01620 |
| `challenge.corr_ret5` | 0.37770 |
| `challenge.corr_rolling_beta60` | 0.00700 |
| `challenge.corr_vol10` | 0.29990 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.93920 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 12.73000 |
| `challenge.mean_ic` | -0.02168 |
| `challenge.nw_t10` | -1.74290 |
| `main.causal_high_vol_ic` | -0.03075 |
| `main.causal_low_vol_ic` | 0.01491 |
| `main.corr_log_float_mv` | 0.05580 |
| `main.corr_low_turn60` | 0.09790 |
| `main.corr_mom_230_20` | 0.06000 |
| `main.corr_ret5` | 0.11820 |
| `main.corr_rolling_beta60` | 0.03680 |
| `main.corr_vol10` | 0.04200 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.95380 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 2.02800 |
| `main.full_ic` | 0.00906 |
| `main.implied_turnover` | 10.66000 |
| `main.mean_ic` | 0.00541 |
| `main.nw_t10` | 0.69500 |
| `main.partial_ic` | 0.00945 |
| `main.partial_t` | 1.93500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）个股隔夜跳空收益的20日滚动均值（经自身波动归一化）刻画的是持续性的隔夜定价偏差/信息延迟，而非单日噪声；长窗口平滑可把双周换手压到14x以下，使0x毛超额转正并覆盖1x成本，同时保留对corr_ret5等传统风格之外的独立残差预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：该假设为研究起点，需由后续实证事实检验；当前程序化裁决为rejects，假设中多项条件未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在验证窗口内的平均秩相关IC为正但幅度很小，NW t(10)未达到常规显著性门槛；分期方向在2020-2021与2022两个子区间均为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项信号，验证窗口全样本 · 边界限制：IC幅度与t值均偏弱，不能据此断言存在稳定独立预测能力。
- **[c3]**（置信度：`high`）在完整控制传统风格后，主项残差IC为正且NW t(10)达到显著性门槛；但部分控制残差IC的t值未达到该门槛。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号，验证窗口，控制corr_ret5等传统风格 · 边界限制：完整控制残差显著而部分控制残差未达门槛，二者结论不一致，需谨慎解读独立预测力。
- **[c4]**（置信度：`high`）主项策略在0x成本下毛超额为正，但在1x与2x交易成本下超额均为负；双周换手高于假设设定的14x上限，且年化收益、IR与Sharpe均为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.beta` · 适用范围：主项策略回测，验证窗口，76次调仓 · 边界限制：成本后超额为负，说明毛超额不足以覆盖交易成本，与假设中“覆盖1x成本”的预期不符。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证信号（收盘/开盘收益的20日滚动均值）的平均IC为负且NW t(10)为负，其语义裁决为unknown；主项与反证信号均与corr_ret5、corr_vol10等传统风格存在相关性，提示主项残差预测力可能部分来自风格暴露而非独立机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`challenge.corr_ret5`、`challenge.corr_vol10` · 适用范围：主项与反证信号对照，验证窗口 · 边界限制：反证语义裁决为unknown，不能据此确认或排除特定机制；相关性仅说明存在风格共线，不构成因果证明。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects：主项平均IC与NW t(10)未达门槛、部分控制残差t未达门槛、1x与2x成本超额为负，历史7项门禁中多项未通过；因此不能声称全部门禁通过或策略具备可交易性。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_t`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：整体门禁裁决 · 边界限制：裁决基于验证窗口与给定成本假设，未覆盖样本外或参数敏感性。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应在样本外区间检验主项信号在完整控制残差下的稳定性，并测试更长平滑窗口或换手约束能否将双周换手压至假设上限以下并改善成本后超额。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`bt.excess_1x`、`main.daily_rank_autocorr` · 适用范围：后续研究设计 · 边界限制：属于待检验方向，当前证据不足以支持结论。
