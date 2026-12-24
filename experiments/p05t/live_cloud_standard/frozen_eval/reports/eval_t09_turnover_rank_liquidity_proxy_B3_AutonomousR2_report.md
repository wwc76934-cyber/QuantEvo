# 换手率时序分位（ts_rank(turn)）相对静态低换手风格的剥离检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当日换手率在其过去中期窗口内的时序百分位（ts_rank(turn, N)），在控制静态低换手因子（low_turn60）与市值后，是否仍具独立于静态流动性风格的预测能力？若被风格完全吸收请诚实判定为伪 Alpha。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(ts_rank(turn, 60))`
- **反证表达式**：`rank(rolling_mean(turn, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.63% |
| `bt.beta` | 0.94960 |
| `bt.excess_0x` | -1.58% |
| `bt.excess_1x` | -6.96% |
| `bt.excess_2x` | -12.04% |
| `bt.ir` | -0.78600 |
| `bt.sharpe` | 0.07350 |
| `bt.turnover` | 21.59880 |
| `challenge.causal_high_vol_ic` | 0.02280 |
| `challenge.causal_low_vol_ic` | -0.06633 |
| `challenge.corr_log_float_mv` | -0.07820 |
| `challenge.corr_low_turn60` | -1.00000 |
| `challenge.corr_mom_230_20` | 0.09380 |
| `challenge.corr_ret5` | -0.03290 |
| `challenge.corr_rolling_beta60` | 0.52220 |
| `challenge.corr_vol10` | 0.48700 |
| `challenge.coverage` | 0.99370 |
| `challenge.daily_rank_autocorr` | 0.99970 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 0.34000 |
| `challenge.mean_ic` | -0.04432 |
| `challenge.nw_t10` | -2.48540 |
| `main.causal_high_vol_ic` | -0.05973 |
| `main.causal_low_vol_ic` | -0.01333 |
| `main.corr_log_float_mv` | 0.01590 |
| `main.corr_low_turn60` | 0.06600 |
| `main.corr_mom_230_20` | -0.05350 |
| `main.corr_ret5` | 0.27360 |
| `main.corr_rolling_beta60` | -0.02240 |
| `main.corr_vol10` | 0.21860 |
| `main.coverage` | 0.99370 |
| `main.daily_rank_autocorr` | 0.60550 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.59500 |
| `main.full_ic` | -0.00623 |
| `main.implied_turnover` | 19.48000 |
| `main.mean_ic` | -0.02479 |
| `main.nw_t10` | -3.02680 |
| `main.partial_ic` | -0.01826 |
| `main.partial_t` | -3.76700 |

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

- **[c1]**（置信度：`high`）研究假设为：动态中证500成分股中，当日换手率在过去中期窗口的时序百分位刻画短期交易活跃度的相对抬升；若在控制静态低换手因子与市值后仍具正向预测力，则存在独立于静态流动性风格的短期交易活跃度Alpha，否则应判定为伪Alpha。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.corr_low_turn60` · 适用范围：动态中证500成分股，样本外评估窗口，主信号为换手率时序百分位，对照为静态低换手因子与市值 · 边界限制：该假设以正向预测力为方向性前提，实际检验结果需由主项IC、残差IC与成本后超额共同裁决。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且统计上显著，分期方向亦不一致；部分控制与完整控制后的残差IC同样为负，未达到正向显著门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：样本外评估窗口内主项信号的全样本与分期统计 · 边界限制：残差IC为负仅说明在给定控制变量下方向与假设相反，不能据此断言存在可交易的负向Alpha。
- **[c3]**（置信度：`high`）回测层面，主项组合在零成本、一倍与二倍交易成本下的超额收益均为负，信息比率与夏普比率偏低，换手率处于较高水平，隐含换手亦显著高于对照信号。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：样本外回测区间，含交易成本边界与换手统计 · 边界限制：回测结果受再平衡频率与成本假设影响，且未覆盖更长期样本。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）对照信号（静态低换手因子）本身呈显著负向预测，且与主项信号相关性很低；主项信号与短期收益、波动率及滚动贝塔存在一定相关性。因此主项信号的弱表现更可能反映其与短期反转、波动等风格暴露的混杂，而非独立的短期交易活跃度Alpha。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_mom_230_20` · 适用范围：主项与对照信号的相关结构及对照信号的方向性证据 · 边界限制：相关性证据不能确立因果机制，仅提供竞争性解释；反证语义裁决为未知，需进一步分层检验。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为拒绝，历史七项门禁均未通过；反证语义裁决为未知，且对照信号在后期分期方向发生反转。因此不能声称信号通过任何正向门禁，结论仅限当前样本外窗口与给定控制变量设定。
  - 依据：`main.days`、`main.coverage`、`challenge.days`、`challenge.coverage`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：评估窗口、覆盖率与门禁裁决边界 · 边界限制：结论外推至其他市场状态、其他窗口长度或其他控制变量组合时需重新验证。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可检验：在更严格的中性化（行业、波动率、短期反转）与分层组合框架下，检验换手率时序百分位是否存在条件性预测力，并考察不同回看窗口与换手约束下的稳健性。
  - 依据：`main.partial_ic`、`main.full_ic`、`main.corr_vol10`、`main.corr_ret5`、`bt.turnover` · 适用范围：后续研究设计建议 · 边界限制：属研究建议，不构成对当前结论的修正。
