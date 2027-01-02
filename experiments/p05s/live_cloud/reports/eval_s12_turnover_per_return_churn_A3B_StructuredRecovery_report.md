# 高换手滞涨摩擦（单位绝对收益所消耗的换手率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期累计换手率与绝对价格变动幅度之比（衡量单位价格波动消耗了多少筹码换手，识别高换手滞涨派发 vs 低换手轻松推动），在控制静态换手率与波动率暴露后，是否对未来五日超额收益具有独立预测价值？请设计竞争反证并严格检验费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-safe_div(rolling_sum(turn, 20), emax(abs(ret(hfq_close, 20)), 0.01)))`
- **反证表达式**：`rank(-rolling_mean(turn, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 20 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.97% |
| `bt.beta` | 0.85050 |
| `bt.excess_0x` | 3.81% |
| `bt.excess_1x` | -0.24% |
| `bt.excess_2x` | -4.13% |
| `bt.ir` | -0.07170 |
| `bt.sharpe` | 0.45490 |
| `bt.turnover` | 15.32470 |
| `challenge.causal_high_vol_ic` | -0.00891 |
| `challenge.causal_low_vol_ic` | 0.07139 |
| `challenge.corr_log_float_mv` | 0.06840 |
| `challenge.corr_low_turn60` | 0.93950 |
| `challenge.corr_mom_230_20` | -0.07370 |
| `challenge.corr_ret5` | 0.01530 |
| `challenge.corr_rolling_beta60` | -0.48990 |
| `challenge.corr_vol10` | -0.55580 |
| `challenge.coverage` | 0.99800 |
| `challenge.daily_rank_autocorr` | 0.99840 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 1.41000 |
| `challenge.mean_ic` | 0.05156 |
| `challenge.nw_t10` | 2.94870 |
| `main.causal_high_vol_ic` | 0.00504 |
| `main.causal_low_vol_ic` | 0.01902 |
| `main.corr_log_float_mv` | 0.07570 |
| `main.corr_low_turn60` | 0.45310 |
| `main.corr_mom_230_20` | -0.04570 |
| `main.corr_ret5` | 0.01860 |
| `main.corr_rolling_beta60` | -0.14910 |
| `main.corr_vol10` | -0.09500 |
| `main.coverage` | 0.99800 |
| `main.daily_rank_autocorr` | 0.84230 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.40900 |
| `main.full_ic` | 0.00655 |
| `main.implied_turnover` | 15.72000 |
| `main.mean_ic` | 0.01557 |
| `main.nw_t10` | 1.59910 |
| `main.partial_ic` | 0.01220 |
| `main.partial_t` | 2.01600 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）中期累计换手率与绝对价格变动幅度之比越低（低换手轻松推动），未来五日超额收益越高；该信息在控制静态换手率水平与波动率暴露后仍具独立预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口 · 边界限制：仅为待检验假设，需以主项IC、全控制残差IC与费后超额共同裁决，不能由单一指标确认。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正，但NW t(10)未达到显著性门槛；分期方向不一致，2023-2024为正而2025转负。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号全样本与分期 · 边界限制：主项显著性不足且分期方向翻转，整体预测稳定性存疑。
- **[c3]**（置信度：`high`）部分控制残差IC为正且t值达到门槛，但完整控制残差IC虽为正，其t值未达到显著性门槛，说明独立预测力在加入全部控制后减弱。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项残差检验 · 边界限制：完整控制下残差显著性不足，不能声称控制静态换手率与波动率后仍稳健独立。
- **[c4]**（置信度：`high`）零成本超额为正，但1x与2x交易成本下超额均为负，且换手负担较高，费后表现不通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项回测费后表现 · 边界限制：高换手使成本侵蚀超额，程序化裁决为rejects，不可声称全部门禁通过。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（静态换手率均值）与主项高度相关，且反证语义判定为对齐、方向显著为正；主项与静态换手率暴露高度重叠，主项信息可能主要反映静态换手率水平而非单位价格推进的筹码消耗。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`main.corr_low_turn60`、`challenge.corr_vol10` · 适用范围：竞争反证语义与相关性结构 · 边界限制：反证语义仅用于竞争解释，不替代主项门禁裁决；相关性高提示共线性风险。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与静态换手率、波动率及滚动贝塔存在相关性，且日度秩自相关较高，信号换手与暴露重叠可能削弱独立性与费后可行性。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.daily_rank_autocorr`、`main.implied_turnover` · 适用范围：主项暴露与换手特征 · 边界限制：相关性为样本内统计，不能直接等同于因果机制。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应在完整控制静态换手率与波动率后，检验主项残差IC的稳定性与分期一致性，并评估降低换手后的费后超额。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续验证设计 · 边界限制：需避免样本内过拟合，并保持反证语义与门禁裁决分离。
