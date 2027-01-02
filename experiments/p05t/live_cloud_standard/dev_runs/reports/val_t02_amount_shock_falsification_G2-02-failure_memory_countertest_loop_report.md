# 放量上涨与放量下跌成交金额变化率的竞争假设检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，成交金额变化率在上涨日与下跌日对未来五日收益的预测方向是否相反？请将无方向成交金额变化率作为竞争解释进行严格反证。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(sign(ret(hfq_close,1)) * safe_div(delta(amount,5), rolling_mean(amount,20)), 20) - rolling_mean(safe_div(delta(amount,5), rolling_mean(amount,20)), 20))`
- **反证表达式**：`rank(rolling_mean(safe_div(delta(amount,5), rolling_mean(amount,20)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 39 / 反证 39 / 联合 39 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -4.42% |
| `bt.beta` | 0.90390 |
| `bt.excess_0x` | -2.42% |
| `bt.excess_1x` | -7.77% |
| `bt.excess_2x` | -12.83% |
| `bt.ir` | -0.86210 |
| `bt.sharpe` | -0.20910 |
| `bt.turnover` | 18.81590 |
| `challenge.causal_high_vol_ic` | -0.04535 |
| `challenge.causal_low_vol_ic` | -0.01014 |
| `challenge.corr_log_float_mv` | 0.03450 |
| `challenge.corr_low_turn60` | 0.04740 |
| `challenge.corr_mom_230_20` | -0.08680 |
| `challenge.corr_ret5` | 0.23970 |
| `challenge.corr_rolling_beta60` | -0.02760 |
| `challenge.corr_vol10` | 0.31070 |
| `challenge.coverage` | 0.99720 |
| `challenge.daily_rank_autocorr` | 0.94440 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 19.10000 |
| `challenge.mean_ic` | -0.01747 |
| `challenge.nw_t10` | -1.82640 |
| `main.causal_high_vol_ic` | 0.00900 |
| `main.causal_low_vol_ic` | 0.00145 |
| `main.corr_log_float_mv` | -0.03630 |
| `main.corr_low_turn60` | -0.10580 |
| `main.corr_mom_230_20` | 0.01090 |
| `main.corr_ret5` | -0.12830 |
| `main.corr_rolling_beta60` | 0.06240 |
| `main.corr_vol10` | -0.12970 |
| `main.coverage` | 0.99720 |
| `main.daily_rank_autocorr` | 0.93300 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 0.66300 |
| `main.full_ic` | 0.00204 |
| `main.implied_turnover` | 16.34000 |
| `main.mean_ic` | 0.00302 |
| `main.nw_t10` | 0.42400 |
| `main.partial_ic` | 0.00466 |
| `main.partial_t` | 1.38500 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，经20日平滑的方向性成交额变化率（上涨日与下跌日符号分离）对未来五日收益的预测方向依赖于当日收益符号，且应显著优于同结构无方向成交额变化率。
  - 依据：`main.mean_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，2020-01-16至2022-12-21验证窗口 · 边界限制：该假设在本次验证中未获支持，主项与反证项均未呈现显著正向预测能力。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项方向性成交额变化率的平均秩相关（mean_ic）接近于零且NW t统计量不显著，未达到预设的正向显著性门槛；全控制残差IC（full_ic）同样接近于零且t值不显著，部分控制残差IC亦未达显著水平。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号在验证窗口的全样本秩相关与残差回归 · 边界限制：仅反映验证窗口内统计显著性，不排除其他窗口或样本外存在弱效应。
- **[c3]**（置信度：`high`）主项策略在零成本、1倍与2倍交易成本下的超额收益均为负，且换手率处于较高水平；年化收益与夏普比率亦为负，信息比率不理想。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.sharpe`、`bt.ir` · 适用范围：主项信号在验证窗口的回测表现（含成本敏感性） · 边界限制：回测基于历史模拟，未考虑冲击成本与容量约束。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）无方向成交额变化率（反证项）的平均秩相关为负且NW t统计量未达显著正向，其方向与主项假设的预期相反；反证语义裁决为unknown，表明无方向项并未被方向性项显著超越，反而呈现弱负向预测，方向性机制缺乏增量证据。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：反证项在验证窗口的竞争性检验 · 边界限制：反证项语义裁决为unknown，不能据此断言无方向项是唯一解释，仅说明方向性假设未获支持。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为rejects，历史七项门禁均未通过；主项在子期间（2020-2021与2022）方向不一致，且与低换手、波动率等风格因子存在一定相关性，信号可能受风格暴露干扰。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_ret5`、`main.daily_rank_autocorr` · 适用范围：验证窗口内的门禁结果与风格相关性诊断 · 边界限制：相关性诊断仅反映线性关联，未做严格正交化；子期间方向不一致提示机制不稳定。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更长样本或不同市场状态下，对方向性成交额变化率与无方向项进行正交化增量检验，并控制低换手与波动率暴露后重新评估其条件预测能力。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：未来研究设计建议 · 边界限制：仅为测试方向建议，不构成当前证据支持。
