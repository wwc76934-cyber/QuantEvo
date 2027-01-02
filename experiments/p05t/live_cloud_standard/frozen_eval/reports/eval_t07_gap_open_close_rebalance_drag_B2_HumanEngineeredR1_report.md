# 日内开收盘收益反转信号的衰减半衰期与换手成本平衡（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，日内收益率（close/open - 1）的短期滚动均值通常伴随极高换手率。请研究不同平滑周期下 0x→1x 交易成本拖累的变化规律，判断其毛超额是否足以覆盖双周调仓摩擦，若不能覆盖须如实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(hfq_close / hfq_open - 1, 20))`
- **反证表达式**：`rank(rolling_mean(hfq_close / hfq_open - 1, 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 5 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -6.23% |
| `bt.beta` | 1.06050 |
| `bt.excess_0x` | -10.82% |
| `bt.excess_1x` | -14.15% |
| `bt.excess_2x` | -17.36% |
| `bt.ir` | -1.04740 |
| `bt.sharpe` | -0.23650 |
| `bt.turnover` | 14.64100 |
| `challenge.causal_high_vol_ic` | -0.07203 |
| `challenge.causal_low_vol_ic` | -0.00101 |
| `challenge.corr_log_float_mv` | 0.09130 |
| `challenge.corr_low_turn60` | -0.02260 |
| `challenge.corr_mom_230_20` | 0.02230 |
| `challenge.corr_ret5` | 0.90080 |
| `challenge.corr_rolling_beta60` | 0.00270 |
| `challenge.corr_vol10` | 0.09740 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.76280 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.01000 |
| `challenge.mean_ic` | -0.01854 |
| `challenge.nw_t10` | -1.71520 |
| `main.causal_high_vol_ic` | -0.07551 |
| `main.causal_low_vol_ic` | -0.01649 |
| `main.corr_log_float_mv` | 0.17880 |
| `main.corr_low_turn60` | -0.09840 |
| `main.corr_mom_230_20` | 0.03740 |
| `main.corr_ret5` | 0.38030 |
| `main.corr_rolling_beta60` | 0.01740 |
| `main.corr_vol10` | 0.24170 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93650 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.47800 |
| `main.full_ic` | -0.00348 |
| `main.implied_turnover` | 13.17000 |
| `main.mean_ic` | -0.03106 |
| `main.nw_t10` | -2.43040 |
| `main.partial_ic` | -0.01841 |
| `main.partial_t` | -2.26900 |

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

- **[c1]**（置信度：`medium`）日内收益（close/open-1）的短期滚动均值刻画日内买卖压力/流动性溢价；拉长平滑窗口应提升信号自相关、降低换手，从而使 1x 成本拖累单调递减；若双周调仓口径下 1x 净超额仍为负，则毛超额不足以覆盖摩擦，应证伪。
  - 依据：`main.mean_ic`、`main.daily_rank_autocorr`、`main.implied_turnover`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23密封留出窗口，双周调仓 · 边界限制：该假设的换手单调性仅在20日与5日两个窗口间被检验，未覆盖更宽窗口网格；自相关与换手的单调关系属理论推断而非直接观测。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（20日滚动均值）平均秩相关为负且绝对值超过门禁阈值，NW t(10)为负且绝对值超过显著性阈值，两个子期方向均为负；程序化门禁裁决为 rejects，主项未通过任何正向门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项信号在密封留出窗口的秩相关与显著性统计 · 边界限制：结论仅针对该窗口与当前样本口径；负向显著不等于可反向交易，需独立检验反向策略的成本与容量。
- **[c3]**（置信度：`high`）在完整控制变量下主项残差 IC 为负且不显著，部分控制残差 IC 为负且显著；主项与低换手、动量、规模等控制变量的相关性均较弱，但与短期收益相关性较高。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.corr_ret5` · 适用范围：主项信号与控制变量的横截面相关及残差化结果 · 边界限制：残差 IC 为负说明控制后信号方向未转为正向；控制变量集合固定，未穷尽所有潜在混杂因子。
- **[c4]**（置信度：`high`）回测口径下主项 0x、1x、2x 成本超额均为负，且随成本倍数上升而进一步恶化；换手率处于高位，年化收益与信息比率均为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.beta` · 适用范围：双周调仓、76次调仓的回测边界内 · 边界限制：回测未包含冲击成本的非线性放大与容量约束；负超额不能直接外推至其他调仓频率或样本外市场状态。
- **[c5]**（置信度：`medium`）挑战项（5日窗口）平均秩相关为负但 NW t(10) 绝对值未达显著性阈值，其日度秩自相关低于主项而隐含换手高于主项；反证语义裁决为 unknown，未构成显著正向反证。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.daily_rank_autocorr`、`challenge.implied_turnover`、`challenge.corr_ret5` · 适用范围：挑战项信号在密封留出窗口的统计与换手特征 · 边界限制：反证语义为 unknown，不能据此断言挑战项支持或否定原假设；挑战项与短期收益高度相关，可能与其构造重叠。

### 竞争解释与反证分析

- **[c6]**（置信度：`medium`）主项负向秩相关可能并非反映可交易的流动性溢价，而是短期反转/收益延续效应在高换手下的机械表现：信号与短期收益高度相关，且在高波动子样本中负向 IC 更强，提示其捕捉的是波动状态下的收益反转而非独立买卖压力。
  - 依据：`main.corr_ret5`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.corr_ret5`、`challenge.causal_high_vol_ic` · 适用范围：主项与挑战项在高低波动子样本及短期收益相关上的表现 · 边界限制：该解释为机制推断，未做正式的中介或正交化检验；高波动子样本 IC 差异也可能来自样本量或波动聚集。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）本研究仅在20日与5日两个平滑窗口、双周调仓口径下检验成本拖累的单调性，无法确认更宽窗口网格下换手与成本拖累是否严格单调递减；且回测边界与密封留出窗口限制了结论的外推范围。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`bt.turnover`、`main.days` · 适用范围：窗口网格与回测边界的方法学约束 · 边界限制：窗口数量有限，单调性结论仅为两点比较；未纳入冲击成本与容量约束。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）后续应在更宽的平滑窗口网格（如5至60日）上系统检验换手与1x成本拖累的单调性，并对信号做短期收益与波动率的正交化，以区分流动性溢价与短期反转机制。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.implied_turnover`、`main.daily_rank_autocorr` · 适用范围：后续研究设计建议 · 边界限制：该测试尚未执行，不能作为当前结论的证据。
