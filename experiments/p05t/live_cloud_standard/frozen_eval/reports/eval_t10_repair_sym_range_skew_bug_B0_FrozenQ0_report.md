# 诊断并修复错误实验：用截断收益代替上涨/下跌天数胜率差（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，前序错误实验试图衡量中期正收益天数占比与负收益天数占比的净胜率差，却错误写成了 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20`（混淆了收益幅度与天数占比且缺失负收益天数项）。请诊断该口径错误，构造严格基于示性函数 I(ret>0) 与 I(ret<0) 的正收益天数占比指标，并检验其独立预测价值与成本表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(rolling_std(ret(hfq_close, 1), 20) <= rolling_mean(rolling_std(ret(hfq_close, 1), 20), 60), 1, -1) * (safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 20), 20) - safe_div(rolling_sum(where(ret(hfq_close, 1) < 0, 1, 0), 20), 20) - rolling_mean(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 20), 20) - safe_div(rolling_sum(where(ret(hfq_close, 1) < 0, 1, 0), 20), 20), 60)))`
- **反证表达式**：`rank(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 20), 20) - safe_div(rolling_sum(where(ret(hfq_close, 1) < 0, 1, 0), 20), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 21 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.78% |
| `bt.beta` | 0.92710 |
| `bt.excess_0x` | -0.79% |
| `bt.excess_1x` | -5.90% |
| `bt.excess_2x` | -10.75% |
| `bt.ir` | -0.85260 |
| `bt.sharpe` | 0.13220 |
| `bt.turnover` | 20.34150 |
| `challenge.causal_high_vol_ic` | -0.02820 |
| `challenge.causal_low_vol_ic` | 0.00194 |
| `challenge.corr_log_float_mv` | 0.10150 |
| `challenge.corr_low_turn60` | 0.00940 |
| `challenge.corr_mom_230_20` | 0.02600 |
| `challenge.corr_ret5` | 0.32400 |
| `challenge.corr_rolling_beta60` | -0.03710 |
| `challenge.corr_vol10` | 0.05320 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.93660 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 13.33000 |
| `challenge.mean_ic` | -0.00550 |
| `challenge.nw_t10` | -0.59700 |
| `main.causal_high_vol_ic` | 0.01464 |
| `main.causal_low_vol_ic` | 0.00970 |
| `main.corr_log_float_mv` | -0.02330 |
| `main.corr_low_turn60` | 0.04980 |
| `main.corr_mom_230_20` | -0.01730 |
| `main.corr_ret5` | 0.03860 |
| `main.corr_rolling_beta60` | -0.01840 |
| `main.corr_vol10` | -0.02300 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.83960 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.58800 |
| `main.full_ic` | 0.00196 |
| `main.implied_turnover` | 20.80000 |
| `main.mean_ic` | 0.01092 |
| `main.nw_t10` | 2.01300 |
| `main.partial_ic` | 0.00634 |
| `main.partial_t` | 1.77800 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）以示性函数 I(ret>0) 与 I(ret<0) 构造的20日正负收益天数占比净胜率差，在低波动状态下刻画趋势延续的胜率优势并具正向5日收益预测力；在高波动状态下该净胜率差更多反映反转与噪声，方向反转或失效；剥离 corr_ret5 风格暴露后，低波状态内的净胜率差应保留独立正向预测力。
  - 依据：`main.mean_ic`、`main.causal_low_vol_ic`、`main.causal_high_vol_ic`、`main.full_ic`、`main.corr_ret5` · 适用范围：动态中证500成分股，5日收益预测，低/高波动状态分层 · 边界限制：该假设的独立预测力与成本后收益均未被门禁通过，仅作为待检验命题而非已证实结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（波动状态符号乘以净胜率差去均值项）的平均秩相关为正且 NW t(10) 达到门禁阈值，分期方向一致为正；但加入部分控制与完整控制后残差 IC 明显收缩，完整控制残差 IC 的 t 值远低于门禁阈值。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：sealed_holdout 评估窗口，主项信号 · 边界限制：残差 IC 收缩仅表明控制变量吸收了大部分截面信息，不构成对具体机制的因果判定。
- **[c3]**（置信度：`high`）主项在 1x 与 2x 交易成本下的超额收益均为负，换手率处于较高水平，隐含换手亦高，成本后表现不满足门禁要求；组合 beta 接近市场且 IR 为负。
  - 依据：`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.beta` · 适用范围：主项回测区间，1x/2x 成本假设 · 边界限制：成本后超额为负与高换手相关，但未单独分解成本与信号衰减的贡献。
- **[c4]**（置信度：`high`）挑战项（纯净胜率差，无波动状态调节）的平均秩相关为负且 NW t(10) 不显著，2025 子期 IC 为负；其与 corr_ret5 的截面相关性明显高于主项，与 corr_vol10 的相关性亦高于主项。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10`、`main.corr_ret5`、`main.corr_vol10` · 适用范围：挑战项对照，sealed_holdout 评估窗口 · 边界限制：相关性为截面秩相关，不能直接等同于暴露归因或因果解释。
- **[c6]**（置信度：`medium`）主项在低波动与高波动状态下的因果分层 IC 均为正，但高波动分层 IC 高于低波动分层 IC，与“低波延续、高波反转”的假设方向不完全一致；挑战项在高波动分层 IC 为负、低波动分层 IC 接近零。
  - 依据：`main.causal_low_vol_ic`、`main.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`challenge.causal_high_vol_ic` · 适用范围：波动状态分层 IC 统计 · 边界限制：分层 IC 为描述性统计，未做分层显著性检验，且分层阈值依赖滚动均值定义。

### 竞争解释与反证分析

- **[c5]**（置信度：`low`）存在一种与主假设竞争的替代解释：主项的正向 IC 未必反映低波动状态下的胜率延续机制，也可能与短期收益风格（corr_ret5）及波动水平（corr_vol10）的暴露有关。该解释仅得到描述性证据的相容支持——完整控制后残差 IC 收缩、反证项平均 IC 为负且不显著——但残差比较无法确定唯一因果驱动因素或各因素的归因份额，因此该竞争解释的成立与否仍属未定。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：主项与挑战项对照，控制变量集合 · 边界限制：控制变量集合的选择会影响残差 IC 大小，反证语义判定为 unknown；残差比较不能确立唯一因果驱动或归因份额，不能据此断言机制被证伪或已被替代解释取代。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）程序化门禁裁决为 rejects：部分控制残差、完整控制残差、1x/2x 成本超额与历史第7项对照均未通过，因此不能声称该指标整体通过检验；此外主项与挑战项换手均偏高，日度秩自相关显示信号持续性有限。
  - 依据：`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr` · 适用范围：整体门禁结论与信号持续性 · 边界限制：门禁未通过不排除在特定子样本或调整换手约束后存在局部有效性。

### 下一步可证伪检验建议

- **[c8]**（置信度：`low`）后续可在降低换手（如延长持有期或加入换手惩罚）与更细波动状态分层下重估净胜率差的增量预测力，并对 corr_ret5 暴露做正交化处理后再检验残差 IC 与成本后超额。
  - 依据：`bt.turnover`、`main.implied_turnover`、`main.corr_ret5`、`main.full_ic` · 适用范围：后续研究设计建议 · 边界限制：仅为测试设计建议，尚未执行，不构成对当前结论的修正。
