# 收盘收益率与成交金额变化的滚动量价相关性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股日收盘收益率与当日成交金额变化率之间的中期滚动相关性（区分量价齐升/缩量下跌的协同结构与放量滞涨/缩量虚涨的背离结构），是否具有独立于反转、换手率与波动率的五日预测价值？请设计有辨别力的反证并评估双周成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(-corr(ret(hfq_close, 1), ret(amount, 1), 20), 5))`
- **反证表达式**：`rank(rolling_mean(-spearman_corr(ret(hfq_close, 1), ret(amount, 1), 60), 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 25 / 反证 65 / 联合 65 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.09% |
| `bt.beta` | 0.85650 |
| `bt.excess_0x` | 1.09% |
| `bt.excess_1x` | -2.87% |
| `bt.excess_2x` | -6.67% |
| `bt.ir` | -0.35260 |
| `bt.sharpe` | 0.30180 |
| `bt.turnover` | 15.37010 |
| `challenge.causal_high_vol_ic` | 0.00473 |
| `challenge.causal_low_vol_ic` | 0.03477 |
| `challenge.corr_log_float_mv` | -0.08330 |
| `challenge.corr_low_turn60` | 0.37380 |
| `challenge.corr_mom_230_20` | -0.11930 |
| `challenge.corr_ret5` | -0.04210 |
| `challenge.corr_rolling_beta60` | -0.26910 |
| `challenge.corr_vol10` | -0.26620 |
| `challenge.coverage` | 0.99280 |
| `challenge.daily_rank_autocorr` | 0.99710 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 3.05000 |
| `challenge.mean_ic` | 0.02736 |
| `challenge.nw_t10` | 2.25750 |
| `main.causal_high_vol_ic` | 0.04574 |
| `main.causal_low_vol_ic` | 0.02111 |
| `main.corr_log_float_mv` | -0.05480 |
| `main.corr_low_turn60` | 0.19380 |
| `main.corr_mom_230_20` | 0.02720 |
| `main.corr_ret5` | -0.10450 |
| `main.corr_rolling_beta60` | -0.16840 |
| `main.corr_vol10` | -0.25420 |
| `main.coverage` | 0.99280 |
| `main.daily_rank_autocorr` | 0.98760 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.51200 |
| `main.full_ic` | 0.00756 |
| `main.implied_turnover` | 11.49000 |
| `main.mean_ic` | 0.02719 |
| `main.nw_t10` | 2.93690 |
| `main.partial_ic` | 0.01439 |
| `main.partial_t` | 2.61000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）个股日收盘收益与成交金额变化率的20日滚动相关为负（缩量上涨/放量下跌）时，未来5日收益更高；该协同结构在控制反转、换手率与波动率后仍具独立预测力，且5日平滑后换手显著下降。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.implied_turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口，5日持有期 · 边界限制：该假设的独立预测力与成本后收益尚未被完整证据支持，需结合后续实证事实解读。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且NW t(10)显著，分期方向一致为正；部分控制残差IC为正且t值显著，但完整控制残差IC虽为正，其t值未达显著门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号全样本与分期检验 · 边界限制：完整控制后残差IC的显著性不足，独立于反转、换手率与波动率的预测力仅得到部分支持。
- **[c3]**（置信度：`high`）主项信号换手负担较高，零成本下超额为正，但在1x与2x交易成本下超额均转为负，IR为负；5日平滑后的隐含换手仍处于较高水平。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`main.implied_turnover` · 适用范围：双周调仓回测，含1x/2x成本情景 · 边界限制：成本后超额为负，双周成本下策略经济价值不成立；换手下降的假设未获支持。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义为稳健性检验且方向一致为正，但主项与换手率、波动率、滚动贝塔等存在明显相关性，且高波动组与低波动组的因果IC差异较大，提示主项预测力可能部分来自波动率/换手率暴露而非纯粹的协同结构。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：反证与因子相关性诊断 · 边界限制：相关性为横截面秩相关，不能直接等同于因果归因；反证语义对齐仅说明方向稳健，不排除竞争解释。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）完整控制残差IC未达显著、1x与2x成本下超额为负，程序化门禁裁决为拒绝；因此不能声称该信号在剔除反转、换手率与波动率后具有稳健独立预测力，也不能声称双周成本下可获利。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：门禁裁决与成本评估 · 边界限制：结论受样本窗口与成本假设约束，未覆盖其他持有期或成本结构。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）建议在更长样本与不同持有期下检验完整控制残差IC的稳定性，并测试更低换手构造（如更长平滑或分档持有）能否在1x成本下转正。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`main.implied_turnover` · 适用范围：后续研究设计 · 边界限制：属研究建议，非当前证据结论。
