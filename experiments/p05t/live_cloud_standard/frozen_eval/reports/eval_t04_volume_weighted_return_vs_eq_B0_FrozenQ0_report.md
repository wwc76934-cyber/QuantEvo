# 成交金额加权收益率与等权收益率差值的增量反证（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期内以成交金额加权的平均日收盘收益率减去同期等权平均日收盘收益率（衡量资金集中成交日是否集中在上涨日或下跌日），是否相对单纯等权累计收益率具有可检验的增量预测价值？请以等权收益率为反证并评估成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean((1 + 0.5 * (safe_div(rolling_std(ret(hfq_close, 1), 20), rolling_mean(rolling_std(ret(hfq_close, 1), 20), 60)) - 1)) * (safe_div(rolling_sum(safe_div(amount, rolling_sum(amount, 60)) * ret(hfq_close, 1), 60), rolling_sum(safe_div(amount, rolling_sum(amount, 60)), 60)) - rolling_mean(ret(hfq_close, 1), 60) - rolling_mean(ret(hfq_close, 20), 1)), 20))`
- **反证表达式**：`rank(rolling_mean(ret(hfq_close, 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 138 / 反证 21 / 联合 138 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.06% |
| `bt.beta` | 1.05400 |
| `bt.excess_0x` | -4.24% |
| `bt.excess_1x` | -7.48% |
| `bt.excess_2x` | -10.61% |
| `bt.ir` | -0.57330 |
| `bt.sharpe` | 0.04150 |
| `bt.turnover` | 13.20110 |
| `challenge.causal_high_vol_ic` | -0.07710 |
| `challenge.causal_low_vol_ic` | -0.01272 |
| `challenge.corr_log_float_mv` | 0.16440 |
| `challenge.corr_low_turn60` | -0.02000 |
| `challenge.corr_mom_230_20` | 0.00870 |
| `challenge.corr_ret5` | 0.42820 |
| `challenge.corr_rolling_beta60` | 0.00120 |
| `challenge.corr_vol10` | 0.21170 |
| `challenge.coverage` | 0.98510 |
| `challenge.daily_rank_autocorr` | 0.93140 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 14.03000 |
| `challenge.mean_ic` | -0.02862 |
| `challenge.nw_t10` | -2.12190 |
| `main.causal_high_vol_ic` | 0.05775 |
| `main.causal_low_vol_ic` | 0.00962 |
| `main.corr_log_float_mv` | -0.19590 |
| `main.corr_low_turn60` | 0.02950 |
| `main.corr_mom_230_20` | -0.14850 |
| `main.corr_ret5` | -0.06170 |
| `main.corr_rolling_beta60` | 0.02640 |
| `main.corr_vol10` | -0.16990 |
| `main.coverage` | 0.98510 |
| `main.daily_rank_autocorr` | 0.99430 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.16100 |
| `main.full_ic` | 0.00129 |
| `main.implied_turnover` | 8.41000 |
| `main.mean_ic` | 0.02150 |
| `main.nw_t10` | 1.55800 |
| `main.partial_ic` | 0.00750 |
| `main.partial_t` | 0.93100 |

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

- **[c1]**（置信度：`medium`）成交金额加权的平均日收益与等权平均日收益之差，在中期窗口内对后续5日收益具有方向性信息，但原始信号被波动率风格与高换手噪声主导；只有在剥离等权累计收益与波动风格后仍保留的残差部分才具增量预测价值，且通过延长平滑窗口与连续波动状态加权可降低换手与风格重叠。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`bt.turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，5日预测期 · 边界限制：该假设的残差增量部分与费后转正条件未获程序化门禁支持，仅作为待检验的研究假设保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正但未达到常规显著性阈值，NW t统计量低于显著性门槛；分期看两个子期方向均为正，但2023-2024子期强度明显弱于2025子期。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号全样本与分期 · 边界限制：主项平均秩相关虽为正，但统计显著性不足，不能据此断言存在稳定预测能力。
- **[c3]**（置信度：`high`）在部分控制与完整控制后，主项残差IC均接近于零且t统计量远低于显著性门槛，说明剥离等权收益与波动风格后增量信息基本消失；完整控制残差IC与t值均未通过门禁。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在部分控制与完整控制回归下的残差表现 · 边界限制：残差IC接近零仅表明在当前控制变量集下增量信息不显著，不排除其他未纳入控制变量下的条件性信息。
- **[c4]**（置信度：`high`）回测层面主项在0x、1x与2x交易成本下的超额收益均为负，且换手率处于较高水平；成本越高超额越差，费后表现未转正。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项策略回测，76次调仓，2023-01至2025-12 · 边界限制：回测结果依赖给定成本假设与调仓频率，未考虑其他执行优化或容量约束。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）以等权累计收益为反证基准时，反证信号的平均秩相关为负且NW t统计量显著为负，与主项方向相反；同时主项与短期收益、波动率及市值等风格因子存在明显相关性，提示主项原始信号可能主要反映风格暴露与短期反转/波动结构，而非独立的资金集中方向信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.corr_mom_230_20` · 适用范围：反证基准与主项风格相关性诊断 · 边界限制：相关性诊断不能直接确立因果归属；反证语义裁决为unknown，需结合残差回归结果综合判断。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，主项在显著性、残差增量与成本后超额等多项门禁上未通过；因此不能声称该信号已通过全部检验或具备可交易的增量预测价值。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：统一协议E_T-1.0门禁裁决 · 边界限制：门禁未通过不排除在更长窗口、不同平滑参数或不同波动状态加权下存在条件性改进空间，但当前证据不支持原假设的强形式。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在严格样本外与滚动窗口中，系统检验延长平滑窗口与连续波动状态加权对残差IC、换手率与费后超额的联合影响，并加入更多风格控制变量以区分资金集中方向信息与波动/反转风格暴露。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr` · 适用范围：信号改进与稳健性检验设计 · 边界限制：该测试为未来研究方向，尚未在当前证据包中执行。
