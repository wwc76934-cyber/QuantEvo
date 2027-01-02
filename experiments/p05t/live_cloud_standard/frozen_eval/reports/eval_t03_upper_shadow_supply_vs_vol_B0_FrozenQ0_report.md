# 长上影线抛压假说 vs 无方向总振幅竞争解释（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期平均上影线占比（(high - emax(open, close)) / (high - low)）是否真正反映上方套牢盘抛压，还是仅仅等价于无方向高波动效应？请必须构造对称下影线占比或无方向振幅作为竞争反证并给出清晰判别。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 60) - rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 60) - 0.5 * rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 60))`
- **反证表达式**：`rank(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 60) - rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 60) + 0.5 * rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.84% |
| `bt.beta` | 0.69440 |
| `bt.excess_0x` | -4.87% |
| `bt.excess_1x` | -6.76% |
| `bt.excess_2x` | -8.62% |
| `bt.ir` | -0.70400 |
| `bt.sharpe` | 0.10620 |
| `bt.turnover` | 7.78550 |
| `challenge.causal_high_vol_ic` | 0.00657 |
| `challenge.causal_low_vol_ic` | -0.02155 |
| `challenge.corr_log_float_mv` | 0.09940 |
| `challenge.corr_low_turn60` | -0.40430 |
| `challenge.corr_mom_230_20` | 0.13520 |
| `challenge.corr_ret5` | 0.01720 |
| `challenge.corr_rolling_beta60` | 0.34720 |
| `challenge.corr_vol10` | 0.33250 |
| `challenge.coverage` | 0.98050 |
| `challenge.daily_rank_autocorr` | 0.99010 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 2.44000 |
| `challenge.mean_ic` | -0.01461 |
| `challenge.nw_t10` | -1.10030 |
| `main.causal_high_vol_ic` | -0.00657 |
| `main.causal_low_vol_ic` | 0.02155 |
| `main.corr_log_float_mv` | -0.09940 |
| `main.corr_low_turn60` | 0.40430 |
| `main.corr_mom_230_20` | -0.13520 |
| `main.corr_ret5` | -0.01720 |
| `main.corr_rolling_beta60` | -0.34720 |
| `main.corr_vol10` | -0.33250 |
| `main.coverage` | 0.98050 |
| `main.daily_rank_autocorr` | 0.99010 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.52600 |
| `main.full_ic` | -0.00271 |
| `main.implied_turnover` | 2.44000 |
| `main.mean_ic` | 0.01461 |
| `main.nw_t10` | 1.10030 |
| `main.partial_ic` | 0.00726 |
| `main.partial_t` | 1.30600 |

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

- **[c1]**（置信度：`medium`）若中期平均上影线占比刻画上方套牢盘抛压，则在剔除无方向振幅与下影线对称项后，其横截面残差应对未来5日收益保持正向预测；若其仅为无方向高波动效应，则正交化残差IC应趋近于零。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，60日滚动窗口，未来5日收益预测 · 边界限制：该假设为研究起点，需以残差IC与对称反证共同判别，单一主项IC不足以确认机制。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项上影线占比的横截面平均秩相关为正，但Newey-West t统计量未达到预设显著性门槛；加入完整控制变量后残差IC转为负值且t统计量为负，部分控制残差IC虽为正但t值亦未达门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：全样本评估窗口，动态中证500成分股 · 边界限制：主项IC方向为正但统计显著性不足，完整控制后方向反转，不能据此确认套牢盘抛压机制。
- **[c3]**（置信度：`high`）对称下影线占比反证项的横截面平均秩相关为负且t统计量为负，与主项方向相反；其与主项在数值上呈镜像关系，且反证语义判定为未知。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：全样本评估窗口，对称下影线占比反证构造 · 边界限制：反证项未呈现显著正向增量预测，无法支持上影线占比具有独立于对称项的判别力。
- **[c4]**（置信度：`high`）策略回测在零成本、1倍与2倍交易成本下的超额收益均为负，信息比与夏普比偏低，换手率处于较高水平，且隐含换手率亦不低。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：回测边界内76次调仓，动态中证500成分股 · 边界限制：成本后超额为负，说明该信号在交易层面不具备可实现的净收益，且高换手进一步侵蚀收益。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项与无方向波动及振幅类变量存在明显横截面相关，且与低换手、滚动贝塔等变量相关；在控制这些变量后残差IC趋近于零并转负，提示主项的正向IC可能主要反映无方向高波动或振幅效应，而非独立的上方套牢盘抛压。
  - 依据：`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_low_turn60`、`main.full_ic`、`main.full_ctrl_t10`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：全样本横截面相关与完整控制残差检验 · 边界限制：相关性与残差检验只能说明主项信息与波动/振幅变量重叠，不能完全排除套牢盘机制与波动效应共存的可能。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为拒绝，主项显著性、部分与完整控制残差、成本后超额及历史对照项均未通过；因此不能声称该信号全部通过验证，也不能将主项正向IC解读为套牢盘抛压的唯一证据。
  - 依据：`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.nw_t10` · 适用范围：统一协议E_T-1.0门禁裁决 · 边界限制：门禁拒绝意味着当前证据不足以支持策略可用性，结论应限定为未通过验证而非机制被证伪。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更严格正交化框架下，将上影线占比对无方向振幅、下影线占比及波动类变量做横截面回归，检验残差对未来收益的增量预测，并比较上下影线对称项的符号与量级差异，以区分套牢盘抛压与无方向高波动。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.mean_ic`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：后续研究设计 · 边界限制：当前数据下残差IC与反证项均未给出显著正向增量，需扩展样本或改进正交化设计后再检验。
