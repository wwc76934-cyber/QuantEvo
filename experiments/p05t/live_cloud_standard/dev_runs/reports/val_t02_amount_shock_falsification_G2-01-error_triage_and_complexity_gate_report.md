# 放量上涨与放量下跌成交金额变化率的竞争假设检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，成交金额变化率在上涨日与下跌日对未来五日收益的预测方向是否相反？请将无方向成交金额变化率作为竞争解释进行严格反证。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(hfq_close/hfq_open-1>0, safe_div(amount, rolling_mean(amount,20))-1, -1*(safe_div(amount, rolling_mean(amount,20))-1)))`
- **反证表达式**：`rank(safe_div(amount, rolling_mean(amount,20))-1)`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -10.10% |
| `bt.beta` | 0.94920 |
| `bt.excess_0x` | -7.16% |
| `bt.excess_1x` | -13.25% |
| `bt.excess_2x` | -18.95% |
| `bt.ir` | -1.30260 |
| `bt.sharpe` | -0.44580 |
| `bt.turnover` | 22.57110 |
| `challenge.causal_high_vol_ic` | -0.02617 |
| `challenge.causal_low_vol_ic` | -0.01485 |
| `challenge.corr_log_float_mv` | 0.04990 |
| `challenge.corr_low_turn60` | 0.07640 |
| `challenge.corr_mom_230_20` | -0.01390 |
| `challenge.corr_ret5` | 0.44550 |
| `challenge.corr_rolling_beta60` | -0.02880 |
| `challenge.corr_vol10` | 0.12880 |
| `challenge.coverage` | 0.99860 |
| `challenge.daily_rank_autocorr` | 0.62270 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 24.23000 |
| `challenge.mean_ic` | -0.01720 |
| `challenge.nw_t10` | -2.35720 |
| `main.causal_high_vol_ic` | -0.00656 |
| `main.causal_low_vol_ic` | -0.00414 |
| `main.corr_log_float_mv` | -0.01450 |
| `main.corr_low_turn60` | -0.00810 |
| `main.corr_mom_230_20` | -0.02180 |
| `main.corr_ret5` | 0.09310 |
| `main.corr_rolling_beta60` | 0.00560 |
| `main.corr_vol10` | 0.00630 |
| `main.coverage` | 0.99860 |
| `main.daily_rank_autocorr` | -0.02020 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -1.48700 |
| `main.full_ic` | -0.00290 |
| `main.implied_turnover` | 24.86000 |
| `main.mean_ic` | -0.00465 |
| `main.nw_t10` | -1.38720 |
| `main.partial_ic` | -0.00438 |
| `main.partial_t` | -1.94600 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，成交金额变化率对未来五日收益的预测方向随当日涨跌状态反转：上涨日放量预示未来五日收益偏低，下跌日放量预示未来五日收益偏高；若成立，条件化版本应显著超越无方向成交金额变化率，且无方向项在全控制回归中残差IC应接近零。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，2020-01-16至2022-12-21验证窗口，20日成交金额均值回看，未来五日收益预测 · 边界限制：该假设在本验证窗口未获程序化门禁支持；方向反转与拥挤/流动性补偿机制仅为待检验解释，不能由当前证据确认。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项条件化成交金额变化率因子的平均秩相关为负且绝对值很小，Newey-West t统计量未达到正向显著性门槛；两个子区间方向均为负，未呈现假设所要求的方向一致为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项因子在验证窗口的横截面预测表现 · 边界限制：该结果仅描述主项因子与未来五日收益的秩相关方向与显著性，不单独识别机制；样本窗口与动态成分股范围限制外推。
- **[c3]**（置信度：`high`）在部分控制与完整控制回归中，主项因子的残差IC均为负且未达到正向显著门槛，完整控制残差t统计量为负；因此不能声称条件化因子在控制常见风格暴露后仍具有正向增量预测力。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项因子对常见风格与流动性等控制变量回归后的残差预测表现 · 边界限制：残差IC接近零或为负只说明在本控制集下无正向增量，不排除未纳入控制变量或非线性关系的影响。
- **[c4]**（置信度：`high`）主项策略在零成本、1倍与2倍交易成本下的超额收益均为负，换手率处于较高水平；成本上升使超额进一步恶化，未满足正超额门槛。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项策略在验证窗口的回测表现与成本敏感性 · 边界限制：回测结果受再平衡频率、交易成本假设与动态成分股处理影响；负超额不能直接等同于因子无信息，但足以否定可交易性主张。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）无方向成交金额变化率作为竞争解释，其平均秩相关为负且Newey-West t统计量显著为负，方向与主项假设所预期的正向增量相反；反证语义判定为未知，不能据此宣称条件化版本显著超越无方向项。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10` · 适用范围：无方向成交金额变化率与条件化主项在验证窗口的横截面预测比较 · 边界限制：反证语义为未知且观测方向为负，说明当前证据不支持“条件化显著超越无方向项”的竞争解释检验；但无方向项自身显著为负也不等于已证明条件反转机制。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为拒绝，历史七项门禁均未通过；因此不能声称主项或反证检验全部通过，也不能将负向或接近零的IC解释为支持所选假设。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：本验证窗口内主项与反证项的整体门禁结论 · 边界限制：拒绝结论限定于当前公式、样本窗口、控制集与成本假设；不构成对更广市场或更长样本的最终否定。

### 证据不足 / 明确标记未知项

- **[c8]**（置信度：`low`）成交金额变化率的方向反转是否由追高拥挤与恐慌抛售后的流动性补偿驱动，当前证据无法确认；现有结果仅表明条件化主项与无方向项均未呈现假设所要求的正向预测结构。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：机制归因层面 · 边界限制：缺少直接度量拥挤度、流动性冲击与投资者行为的微观数据；机制解释只能作为待检验假设。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应检验条件化成交金额变化率在不同波动状态、流动性分组与市场阶段中的稳定性，并引入更完整的拥挤度与流动性冲击代理变量，以区分方向反转机制与无方向成交金额变化率的负向预测。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.corr_vol10`、`challenge.corr_vol10` · 适用范围：机制区分与稳健性扩展检验 · 边界限制：当前高/低波动条件IC均为负，尚不足以支持方向反转机制；未来检验需预注册分组与多重检验控制。
