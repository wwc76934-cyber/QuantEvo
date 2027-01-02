# 放量上涨与放量下跌成交金额变化率的竞争假设检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，成交金额变化率在上涨日与下跌日对未来五日收益的预测方向是否相反？请将无方向成交金额变化率作为竞争解释进行严格反证。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(hfq_close > hfq_open, safe_div(amount, rolling_mean(amount, 20)) - 1, where(hfq_close < hfq_open, -(safe_div(amount, rolling_mean(amount, 20)) - 1), 0)))`
- **反证表达式**：`rank(safe_div(amount, rolling_mean(amount, 20)) - 1)`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -10.02% |
| `bt.beta` | 0.95850 |
| `bt.excess_0x` | -7.05% |
| `bt.excess_1x` | -13.17% |
| `bt.excess_2x` | -18.90% |
| `bt.ir` | -1.30190 |
| `bt.sharpe` | -0.43950 |
| `bt.turnover` | 22.65250 |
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
| `main.causal_high_vol_ic` | -0.00905 |
| `main.causal_low_vol_ic` | -0.00434 |
| `main.corr_log_float_mv` | -0.00790 |
| `main.corr_low_turn60` | -0.01150 |
| `main.corr_mom_230_20` | -0.01610 |
| `main.corr_ret5` | 0.10330 |
| `main.corr_rolling_beta60` | 0.00990 |
| `main.corr_vol10` | 0.01770 |
| `main.coverage` | 0.99860 |
| `main.daily_rank_autocorr` | -0.02350 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -1.43100 |
| `main.full_ic` | -0.00281 |
| `main.implied_turnover` | 24.88000 |
| `main.mean_ic` | -0.00532 |
| `main.nw_t10` | -1.54590 |
| `main.partial_ic` | -0.00437 |
| `main.partial_t` | -1.91100 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，方向条件化成交金额变化率（上涨日取正、下跌日取负）对未来五日收益的预测方向相反；若该条件化信号与无方向成交金额变化率相比无显著增量，则方向条件化假设被反证。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：动态中证500成分股，2020-01-16至2022-12-21验证窗口，未来五日收益预测 · 边界限制：假设本身为待检验命题，当前证据显示主项与竞争项均未呈现显著正向预测，方向条件化未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项方向条件化信号的平均秩相关为负且未达到统计显著，NW t(10) 亦为负；在部分控制与完整控制残差下，残差 IC 与对应 t 值同样为负，未通过正向显著性门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：验证窗口全样本，动态中证500成分股，主项信号 · 边界限制：仅反映该窗口与给定控制变量集下的统计表现，不构成对信号在其他样本或参数下无效的证明。
- **[c3]**（置信度：`high`）主项策略在零成本、1x 与 2x 交易成本下的超额收益均为负，换手率处于较高水平，且年化收益、IR 与 Sharpe 均为负；程序化门禁裁决为 rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：验证窗口回测，动态中证500成分股，主项信号 · 边界限制：回测结果受换手与成本假设影响，且门禁裁决为程序化综合结论，不可外推为所有方向条件化构造均无效。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）无方向成交金额变化率作为竞争解释，其平均秩相关与 NW t(10) 均为负，反证语义判定为 opposed；主项与竞争项在方向与显著性上均未呈现正向预测，方向条件化未显示出相对无方向基准的增量优势。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10` · 适用范围：验证窗口，动态中证500成分股，主项与竞争项对比 · 边界限制：反证语义与历史七门禁参考严格分离；竞争项为负不直接等同于主项方向条件化被唯一证伪，需结合增量检验解读。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与竞争项的日度秩自相关、覆盖率及与常见风格因子的相关性存在差异，且样本仅覆盖单一验证窗口与动态中证500成分股，结论受样本范围、控制变量集与换手成本假设约束。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.coverage`、`challenge.coverage`、`main.corr_ret5`、`challenge.corr_ret5`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：验证窗口，动态中证500成分股，主项与竞争项 · 边界限制：未覆盖其他市场状态、其他指数成分或更长历史区间，换手与成本敏感性可能改变结论。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在扩展样本与分期窗口上检验方向条件化信号相对无方向基准的增量 IC，并考察不同换手约束与成本假设下的稳健性，以区分方向条件化假设与无方向竞争解释。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.full_ic`、`bt.turnover` · 适用范围：未来研究设计，动态中证500成分股及可比样本 · 边界限制：为研究建议而非已证结论，需独立样本与预注册检验流程支持。
