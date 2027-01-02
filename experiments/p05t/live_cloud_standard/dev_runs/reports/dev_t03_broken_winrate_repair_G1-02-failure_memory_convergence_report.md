# 修复正收益天数占比的错误公式实现（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，历史实验误用 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20` 衡量正收益天数占比（实际计算的是截断涨幅均值而非 I(ret>0) 胜率）。请修复为严格的正收益天数占比指标，并检验其在控制风格与交易成本后的独立价值。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(rolling_mean(where(ret(hfq_close, 1) > 0, 1, 0), 60), 20))`
- **反证表达式**：`neutral(rolling_mean(rolling_mean(positive(ret(hfq_close, 1)), 60), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 80 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.37% |
| `bt.beta` | 1.00610 |
| `bt.excess_0x` | 4.81% |
| `bt.excess_1x` | 2.65% |
| `bt.excess_2x` | 0.52% |
| `bt.ir` | 0.38510 |
| `bt.sharpe` | 0.28250 |
| `bt.turnover` | 7.03130 |
| `challenge.causal_high_vol_ic` | -0.03604 |
| `challenge.causal_low_vol_ic` | -0.03820 |
| `challenge.corr_log_float_mv` | 0.22840 |
| `challenge.corr_low_turn60` | -0.49800 |
| `challenge.corr_mom_230_20` | 0.40620 |
| `challenge.corr_ret5` | -0.02520 |
| `challenge.corr_rolling_beta60` | 0.29040 |
| `challenge.corr_vol10` | 0.48000 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.99930 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 0.97000 |
| `challenge.mean_ic` | -0.03775 |
| `challenge.nw_t10` | -3.98250 |
| `main.causal_high_vol_ic` | -0.00961 |
| `main.causal_low_vol_ic` | -0.00995 |
| `main.corr_log_float_mv` | 0.18810 |
| `main.corr_low_turn60` | -0.12690 |
| `main.corr_mom_230_20` | 0.29170 |
| `main.corr_ret5` | 0.01140 |
| `main.corr_rolling_beta60` | 0.06770 |
| `main.corr_vol10` | 0.16870 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.99880 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -0.13500 |
| `main.full_ic` | -0.00079 |
| `main.implied_turnover` | 1.91000 |
| `main.mean_ic` | -0.00988 |
| `main.nw_t10` | -1.23760 |
| `main.partial_ic` | -0.00624 |
| `main.partial_t` | -1.06000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）严格正收益天数占比（I(ret>0) 的 60 日频率，经行业中性化与 20 日平滑）刻画的是中期收益分布偏度/持续性而非截断涨幅均值；若其独立信息真实存在，则全控制残差 IC 与 0x 毛超额应较 node-01 改善，且 1x 成本拖累应压到可覆盖范围。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_0x`、`bt.excess_1x` · 适用范围：动态中证500成分股，验证窗口 2020-01-16 至 2022-12-21 · 边界限制：该假设为待检验命题，本报告仅给出检验结果，不构成对机制成立的确认。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（严格正收益天数占比）在验证窗口的平均秩相关为负且绝对值很小，Newey-West t(10) 未达显著，两个子期方向一致为负；部分控制残差 IC 与完整控制残差 IC 均为负且不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：验证窗口全样本与 2020-2021、2022 两个子期 · 边界限制：仅反映该样本窗口与给定中性化/平滑设定下的统计表现，不外推至其他市场或参数。
- **[c3]**（置信度：`high`）主项回测在 0x、1x、2x 交易成本下的超额收益均为正，但换手水平较高，且 2x 成本下超额已接近零；年化收益、IR 与 Sharpe 均处于较低水平。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：验证窗口回测，76 次调仓，purge gap 已遵守 · 边界限制：超额为正不等于信号具备统计显著的预测力；换手与成本敏感性表明净收益对成本假设高度敏感。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证对照（截断涨幅均值版本）在验证窗口呈现显著为负的平均秩相关与显著负的 NW t(10)，语义裁决为 alert；同时主项与低换手、波动率、滚动 beta 等风格因子存在可观相关性，提示主项表现可能更多反映风格暴露与负向选择效应，而非独立的收益分布偏度信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_log_float_mv` · 适用范围：验证窗口，反证语义与主项风格相关性 · 边界限制：相关性不等于因果；反证语义裁决与历史 7 门禁参考严格分离，不能直接替代主项门禁结论。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为 rejects：主项平均秩相关、NW t、分期方向一致性、部分与完整控制残差 IC 等多项门禁未通过，仅 1x/2x 成本超额为正一项通过；因此不能声称该修复指标具备经控制风格与成本后的独立价值。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.partial_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0 统一协议下的程序化裁决 · 边界限制：裁决基于当前样本窗口与给定公式设定，结论受样本期与参数选择约束。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更长样本与不同窗口长度、平滑参数下复检严格正收益天数占比，并加入更严格的风格正交化与行业中性化对照，以区分独立信息与风格暴露。
  - 依据：`main.days`、`main.coverage`、`main.corr_ret5`、`main.corr_mom_230_20` · 适用范围：后续研究设计建议 · 边界限制：仅为测试方向建议，不构成对当前结论的修正。
