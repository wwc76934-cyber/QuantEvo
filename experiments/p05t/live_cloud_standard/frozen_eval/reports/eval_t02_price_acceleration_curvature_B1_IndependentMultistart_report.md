# 中期价格收益二阶加速度（近期收益减前期收益）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期收盘收益率（如近10日）相对前一段滞后同长度收盘收益率的二阶加速度变化，在剥离一阶传统动量与短期反转暴露后，是否具有独立的未来五日预测价值？请设计一阶动量反证并检验换手与费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(delta(ret(hfq_close, 10), 10))`
- **反证表达式**：`rank(ret(hfq_close, 10))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 11 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -6.08% |
| `bt.beta` | 1.04770 |
| `bt.excess_0x` | -8.45% |
| `bt.excess_1x` | -14.02% |
| `bt.excess_2x` | -19.25% |
| `bt.ir` | -1.38280 |
| `bt.sharpe` | -0.24640 |
| `bt.turnover` | 24.10500 |
| `challenge.causal_high_vol_ic` | -0.08091 |
| `challenge.causal_low_vol_ic` | -0.00992 |
| `challenge.corr_log_float_mv` | 0.11480 |
| `challenge.corr_low_turn60` | 0.02090 |
| `challenge.corr_mom_230_20` | 0.01060 |
| `challenge.corr_ret5` | 0.64320 |
| `challenge.corr_rolling_beta60` | -0.01780 |
| `challenge.corr_vol10` | 0.14460 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.86920 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.63000 |
| `challenge.mean_ic` | -0.02745 |
| `challenge.nw_t10` | -2.04780 |
| `main.causal_high_vol_ic` | -0.04363 |
| `main.causal_low_vol_ic` | -0.00741 |
| `main.corr_log_float_mv` | 0.01420 |
| `main.corr_low_turn60` | 0.00060 |
| `main.corr_mom_230_20` | 0.01900 |
| `main.corr_ret5` | 0.45820 |
| `main.corr_rolling_beta60` | 0.01190 |
| `main.corr_vol10` | 0.05950 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.82060 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.35200 |
| `main.full_ic` | -0.00191 |
| `main.implied_turnover` | 36.71000 |
| `main.mean_ic` | -0.01635 |
| `main.nw_t10` | -1.48350 |
| `main.partial_ic` | -0.01097 |
| `main.partial_t` | -1.80300 |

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

- **[c1]**（置信度：`medium`）个股近10日收盘收益率相对滞后10日同长度收益率的二阶加速度，在控制一阶10日动量与5日短期反转暴露后，仍对未来5日收益具有独立预测价值；若该信息仅为一阶动量的非线性重述，则控制后残差IC应趋近于零。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，未来5日收益预测 · 边界限制：该假设为待检验命题，程序化裁决为rejects，未获证据支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且未达到正向显著性门槛，NW t统计量亦未达到常规显著性水平；在部分控制与完整控制一阶动量及短期反转暴露后，残差IC仍为负且不显著，完整控制残差t统计量接近零。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在全样本及控制暴露后的截面预测表现 · 边界限制：仅反映样本内评估窗口的统计表现，不构成因果推断。
- **[c3]**（置信度：`high`）主项策略在零成本、1倍与2倍交易成本下的超额收益均为负，换手率处于较高水平，隐含换手亦高，费后表现随成本上升进一步恶化。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项信号的回测换手与费后超额表现 · 边界限制：回测结果受样本区间与执行假设约束，不能外推至其他市场环境。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）一阶10日动量反证信号的平均秩相关为负且NW t统计量显著为负，与主项信号方向相反；同时主项与5日短期反转暴露的相关性较高，提示二阶加速度信号可能主要承载短期反转或一阶动量的非线性重述，而非独立增量信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`challenge.corr_ret5`、`main.corr_mom_230_20` · 适用范围：一阶动量反证与暴露相关性诊断 · 边界限制：反证语义裁决为unknown，相关性诊断不能单独确立机制归属。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为rejects，主项平均秩相关、NW t统计量、分期方向一致性、部分与完整控制残差IC及成本后超额等多项门槛均未通过，因此不能声称该信号具有独立预测价值或全部检验通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：统一协议E_T-1.0下的门禁裁决结论 · 边界限制：裁决基于当前样本切分与评估窗口，结论受协议设定约束。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在不同市场状态与波动分层下检验二阶加速度信号的增量信息，并采用更严格的非线性正交化与换手约束，以区分其与短期反转及一阶动量的机制重叠。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.corr_vol10`、`main.daily_rank_autocorr` · 适用范围：未来研究设计建议 · 边界限制：仅为研究建议，未在当前证据中验证。
