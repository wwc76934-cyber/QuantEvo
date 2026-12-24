# 成交金额加权收益率与等权收益率差值的增量反证（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期内以成交金额加权的平均日收盘收益率减去同期等权平均日收盘收益率（衡量资金集中成交日是否集中在上涨日或下跌日），是否相对单纯等权累计收益率具有可检验的增量预测价值？请以等权收益率为反证并评估成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(rolling_sum(amount * ret(hfq_close, 1), 20), rolling_sum(amount, 20)) - rolling_mean(ret(hfq_close, 1), 20), 20))`
- **反证表达式**：`neutral(rolling_mean(ret(hfq_close, 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 21 / 联合 40 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.75% |
| `bt.beta` | 0.97900 |
| `bt.excess_0x` | -2.96% |
| `bt.excess_1x` | -5.93% |
| `bt.excess_2x` | -8.80% |
| `bt.ir` | -0.98960 |
| `bt.sharpe` | 0.12610 |
| `bt.turnover` | 11.96570 |
| `challenge.causal_high_vol_ic` | -0.05183 |
| `challenge.causal_low_vol_ic` | -0.00168 |
| `challenge.corr_log_float_mv` | 0.14710 |
| `challenge.corr_low_turn60` | 0.00490 |
| `challenge.corr_mom_230_20` | 0.01220 |
| `challenge.corr_ret5` | 0.34720 |
| `challenge.corr_rolling_beta60` | -0.03830 |
| `challenge.corr_vol10` | 0.14300 |
| `challenge.coverage` | 0.99590 |
| `challenge.daily_rank_autocorr` | 0.93140 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 13.86000 |
| `challenge.mean_ic` | -0.01406 |
| `challenge.nw_t10` | -1.39620 |
| `main.causal_high_vol_ic` | 0.02013 |
| `main.causal_low_vol_ic` | 0.02654 |
| `main.corr_log_float_mv` | -0.04310 |
| `main.corr_low_turn60` | 0.20330 |
| `main.corr_mom_230_20` | 0.00060 |
| `main.corr_ret5` | -0.01790 |
| `main.corr_rolling_beta60` | -0.14600 |
| `main.corr_vol10` | -0.24720 |
| `main.coverage` | 0.99590 |
| `main.daily_rank_autocorr` | 0.99500 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.51700 |
| `main.full_ic` | 0.01085 |
| `main.implied_turnover` | 7.03000 |
| `main.mean_ic` | 0.02496 |
| `main.nw_t10` | 4.31680 |
| `main.partial_ic` | 0.02019 |
| `main.partial_t` | 4.08900 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在中证500动态成分股中，成交金额加权平均日收益与等权平均日收益之差（衡量资金集中成交日的方向）在中期内对未来5日收益具有正向预测价值：资金集中于下跌日（该差值为负）对应后续收益偏强，资金集中于上涨日对应后续偏弱；该信息相对单纯等权累计收益具有增量，且经行业中性化与20日平滑后换手与低波风格暴露下降。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`main.corr_vol10`、`main.implied_turnover` · 适用范围：中证500动态成分股，2023-01-09至2025-12-23评估窗口，5日预测期 · 边界限制：该假设为待检验命题，其增量性与可交易性需由后续实证与成本检验裁决。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在评估窗口内的平均秩相关为正且统计显著，分期方向一致为正；在控制等权累计收益后，部分控制残差IC与完整控制残差IC均为正且显著，说明相对单纯等权累计收益存在统计意义上的增量信息。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，全样本与分期（2023_2024、2025） · 边界限制：统计显著性不等于经济显著性；残差IC为正仅表明增量信息存在，不表明其可覆盖交易成本。
- **[c3]**（置信度：`high`）主项信号在零成本、1倍与2倍交易成本下的超额收益均为负，信息比率与夏普比率偏低，且换手率与隐含换手率处于较高水平；历史门禁中成本相关项未通过，程序化裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：回测边界内76次调仓，2023-01-16至2025-12-22执行 · 边界限制：超额为负且换手高，表明该信号在当前构造下不具备成本后可交易性；裁决为rejects，不能声称全部门禁通过。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）以等权累计收益为反证时，反证信号的平均秩相关为负且不显著，分期方向不一致（2023_2024为正、2025为负），反证语义裁决为unknown；这提示主项的增量信息可能部分来自与等权收益不同的风格暴露（如低波、低换手、滚动贝塔），而非纯粹的成交集中方向机制，主项与反证的相关性结构需据此解读。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10`、`challenge.corr_low_turn60`、`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_rolling_beta60` · 适用范围：反证信号与主项信号的相关性及分期表现 · 边界限制：反证语义为unknown，不能据此断言主项机制被证伪或唯一成立；风格暴露解释为竞争性假说，尚未做进一步正交化检验。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项信号换手率与隐含换手率偏高，日度秩自相关虽高但成本后超额为负；样本仅覆盖单一指数动态成分与有限评估窗口，且反证方向未获显著支持，因此结论的外推性与机制归因均受限。
  - 依据：`bt.turnover`、`main.implied_turnover`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.days`、`challenge.days` · 适用范围：评估窗口与样本覆盖 · 边界限制：未覆盖其他指数、其他预测期与更长历史；成本假设为1倍/2倍线性成本，未考虑冲击成本非线性。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应检验：对主项信号做行业与风格正交化后重估残差IC与成本后超额，检验降低换手的平滑参数敏感性，并在独立样本外窗口复核反证方向与增量性，以区分成交集中方向机制与低波/低换手风格暴露。
  - 依据：`main.full_ic`、`main.partial_ic`、`main.corr_vol10`、`main.corr_low_turn60`、`challenge.corr_ret5`、`bt.excess_1x` · 适用范围：后续研究设计 · 边界限制：为待执行检验，不构成当前结论。
