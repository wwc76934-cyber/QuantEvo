# Amihud 单位成交额价格冲击的相对变化趋势（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股单位成交金额引发的价格波动幅度（|日收益率|/成交金额，Amihud 非流动性代理）相对自身中长期水平的变化趋势，是否对未来五日超额收益具有独立预测能力？请明确控制规模、换手率与波动率风格，设计有辨别力的反证，并评估真实交易成本下的可实施性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`cs_zscore(safe_div(rolling_mean(safe_div(rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 20), rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 120)), 20), rolling_std(abs(hfq_close / hfq_open - 1), 20)))`
- **反证表达式**：`rank(safe_div(rolling_mean(safe_div(rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 20), rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 60)), 20), rolling_std(abs(hfq_close / hfq_open - 1), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 139 / 反证 79 / 联合 139 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 9.83% |
| `bt.beta` | 0.67240 |
| `bt.excess_0x` | 3.70% |
| `bt.excess_1x` | 0.55% |
| `bt.excess_2x` | -2.51% |
| `bt.ir` | -0.02810 |
| `bt.sharpe` | 0.58250 |
| `bt.turnover` | 11.90180 |
| `challenge.causal_high_vol_ic` | 0.03584 |
| `challenge.causal_low_vol_ic` | 0.07526 |
| `challenge.corr_log_float_mv` | -0.09640 |
| `challenge.corr_low_turn60` | 0.47170 |
| `challenge.corr_mom_230_20` | -0.12440 |
| `challenge.corr_ret5` | -0.00460 |
| `challenge.corr_rolling_beta60` | -0.41750 |
| `challenge.corr_vol10` | -0.72050 |
| `challenge.coverage` | 0.98470 |
| `challenge.daily_rank_autocorr` | 0.97700 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 6.15000 |
| `challenge.mean_ic` | 0.06553 |
| `challenge.nw_t10` | 4.33110 |
| `main.causal_high_vol_ic` | 0.03160 |
| `main.causal_low_vol_ic` | 0.07253 |
| `main.corr_log_float_mv` | -0.12170 |
| `main.corr_low_turn60` | 0.49410 |
| `main.corr_mom_230_20` | -0.17110 |
| `main.corr_ret5` | -0.00240 |
| `main.corr_rolling_beta60` | -0.38350 |
| `main.corr_vol10` | -0.68890 |
| `main.coverage` | 0.98470 |
| `main.daily_rank_autocorr` | 0.98000 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 4.17700 |
| `main.full_ic` | 0.02055 |
| `main.implied_turnover` | 5.36000 |
| `main.mean_ic` | 0.06243 |
| `main.nw_t10` | 4.14280 |
| `main.partial_ic` | 0.04697 |
| `main.partial_t` | 7.25900 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，Amihud 非流动性代理相对自身120日中长期水平的20日平滑趋势，在控制规模、换手率与波动率风格后，仍对未来5日超额收益具有正向独立预测力；且通过20日信号平滑与横截面标准化可将双周换手压降至8x以下，使1x费后超额转正。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口，5日持有期 · 边界限制：该假设的换手压降与1x费后转正部分未被程序化门禁支持，需视为待检验而非已确立。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正且统计显著，Newey-West t(10) 超过常规阈值；在剥离规模、换手率与波动率等风格后，完整控制残差 IC 仍为正且 t 值显著，部分控制残差 IC 亦为正且显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号，样本外窗口全样本 · 边界限制：残差 IC 为正仅表明在给定控制变量集下存在增量信息，不构成对唯一生成机制的证明。
- **[c3]**（置信度：`high`）主项信号与波动率风格呈较强负相关、与低换手特征呈正相关，与规模、动量及滚动贝塔亦存在一定相关性；按波动率分组后，低波动组的因果 IC 高于高波动组，说明信号表现与波动率风格暴露密切相关。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_log_float_mv`、`main.corr_mom_230_20`、`main.corr_rolling_beta60`、`main.causal_low_vol_ic`、`main.causal_high_vol_ic` · 适用范围：主项信号横截面相关与波动率分组 · 边界限制：相关性为横截面统计关联，不能直接推断因果方向；低换手相关为正指向信号偏向更低原始换手个股。
- **[c4]**（置信度：`high`）在真实交易成本评估中，主项信号零成本超额为正，1x 成本下超额仅小幅为正，2x 成本下超额转为负；实际回测换手显著高于信号隐含换手，换手负担是费后收益的主要拖累，程序化门禁因成本项未通过而整体裁决为拒绝。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir` · 适用范围：主项信号回测，76次再平衡，双周换手口径 · 边界限制：门禁裁决为拒绝，不能声称全部门禁通过；换手差异可能源于再平衡执行与信号平滑口径不一致。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义检验采用较短60日基准的同类构造，其平均 IC 与 NW t 值均显著为正且方向与预期一致，语义判定为对齐；这表明主项的正向预测力并非仅由120日基准窗口的特定选择所驱动，但也提示信号可能部分反映更短周期的流动性/波动率共同成分，而非独立的长期非流动性趋势。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`challenge.implied_turnover` · 适用范围：反证构造（60日基准）与主项构造对比 · 边界限制：反证语义为稳健性对齐，不能替代对竞争机制的排他性检验；反证同样与波动率风格高度相关。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项信号在2025子期的平均 IC 与 NW t 值明显弱于2023-2024子期，预测力存在时间衰减迹象；同时信号与波动率风格高度相关，残差化后 IC 大幅下降，独立增量信息有限。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.corr_vol10` · 适用范围：子期稳定性与风格剥离后的增量信息 · 边界限制：子期样本长度有限，2025子期显著性不足可能受样本量影响，需更长样本确认衰减是否持续。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应检验不同信号平滑窗口与再平衡频率组合下的换手—费后收益权衡，并测试在更严格成本假设与容量约束下信号是否仍具可实施性，同时用更长样本验证2025年预测力衰减的持续性。
  - 依据：`bt.turnover`、`bt.excess_1x`、`bt.excess_2x`、`main.implied_turnover`、`main.daily_rank_autocorr` · 适用范围：信号构造参数与交易实施性 · 边界限制：当前证据仅覆盖单一平滑与再平衡设定，无法外推至其他参数组合。
