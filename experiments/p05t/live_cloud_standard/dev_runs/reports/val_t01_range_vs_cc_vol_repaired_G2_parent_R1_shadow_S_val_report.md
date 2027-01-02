# 高低振幅与收盘对收盘波动率之比（修正口径验证）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股基于最高价/最低价振幅衡量的日内波动幅度（log(high/low) 滚动均值）与传统收盘对收盘收益率标准差之比，在控制静态波动率后是否具备独立预测价值？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 20), rolling_std(ret(hfq_close, 1), 20)))`
- **反证表达式**：`rank(rolling_std(ret(hfq_close, 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.86% |
| `bt.beta` | 0.88210 |
| `bt.excess_0x` | 4.47% |
| `bt.excess_1x` | -0.74% |
| `bt.excess_2x` | -5.70% |
| `bt.ir` | -0.09860 |
| `bt.sharpe` | 0.13960 |
| `bt.turnover` | 17.11740 |
| `challenge.causal_high_vol_ic` | -0.05071 |
| `challenge.causal_low_vol_ic` | -0.05538 |
| `challenge.corr_log_float_mv` | 0.24610 |
| `challenge.corr_low_turn60` | -0.56520 |
| `challenge.corr_mom_230_20` | 0.33820 |
| `challenge.corr_ret5` | 0.02800 |
| `challenge.corr_rolling_beta60` | 0.44120 |
| `challenge.corr_vol10` | 0.86320 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.98310 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 4.97000 |
| `challenge.mean_ic` | -0.05441 |
| `challenge.nw_t10` | -4.15060 |
| `main.causal_high_vol_ic` | -0.00589 |
| `main.causal_low_vol_ic` | 0.00878 |
| `main.corr_log_float_mv` | 0.01970 |
| `main.corr_low_turn60` | 0.13260 |
| `main.corr_mom_230_20` | 0.05860 |
| `main.corr_ret5` | -0.03710 |
| `main.corr_rolling_beta60` | -0.20420 |
| `main.corr_vol10` | -0.36250 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93130 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -0.56300 |
| `main.full_ic` | -0.00273 |
| `main.implied_turnover` | 14.04000 |
| `main.mean_ic` | 0.00573 |
| `main.nw_t10` | 0.84890 |
| `main.partial_ic` | 0.00809 |
| `main.partial_t` | 1.70100 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，个股日内振幅（log(high/low) 滚动均值）与传统收盘对收盘收益率标准差之比，在控制静态波动率后仍可能包含独立的短期收益预测信息，且方向为正。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：动态中证500成分股，验证期2020-01-16至2022-12-21 · 边界限制：该假设在本次检验中未获得支持，主项IC、部分控制残差IC与完整控制残差IC均未达到预设显著性门槛。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关与NW t统计量均未达到预设门槛，且分期方向不一致：2020-2021子期为正，2022子期为负。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：验证期全样本及两个子期 · 边界限制：样本仅覆盖验证期，未包含更早期与更晚期的市场状态。
- **[c3]**（置信度：`high`）在部分控制与完整控制静态波动率后，主项残差IC均未达到预设的正向显著门槛，完整控制残差IC方向为负且t统计量不显著。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：验证期全样本 · 边界限制：控制变量集限于静态波动率及相关协变量，未穷尽所有潜在混杂因素。
- **[c4]**（置信度：`high`）回测中主项在零成本下超额为正，但在1x与2x交易成本下超额均为负，且换手率处于较高水平，IR与Sharpe均偏弱。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：验证期回测，76次调仓 · 边界限制：成本假设为线性比例成本，未考虑冲击成本的非线性与容量约束。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（传统收盘对收盘收益率标准差）在验证期呈现显著为负的平均IC与NW t统计量，且与主项存在明显相关性；主项的正向信号可能主要反映静态波动率暴露而非独立信息，但反证语义判定为unknown，不能据此断言唯一机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`challenge.corr_vol10` · 适用范围：验证期全样本 · 边界限制：反证语义判定为unknown，且反证方向与假设预期相反，机制解释需谨慎。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）主项与静态波动率、低换手、动量及滚动beta等协变量存在一定相关性，且日度秩自相关较高，信号可能受既有风格暴露与持续性影响；程序化裁决为rejects，七项历史门禁均未通过。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_rolling_beta60`、`main.daily_rank_autocorr` · 适用范围：验证期全样本 · 边界限制：相关性为线性秩相关，未刻画非线性暴露；门禁结论依赖预设阈值。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同市场状态下，采用非线性控制与分层中性化方法，检验日内振幅与日间波动之比是否在剔除静态波动率暴露后仍具备增量预测能力。
  - 依据：`main.full_ic`、`main.partial_ic`、`main.coverage` · 适用范围：未来扩展研究 · 边界限制：当前证据不足以支持该方向，需重新设计检验框架。
