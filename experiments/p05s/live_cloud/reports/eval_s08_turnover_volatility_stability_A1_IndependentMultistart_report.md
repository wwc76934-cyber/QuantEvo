# 换手率自身的波动率与变异系数（筹码交易稳定性）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期换手率的标准差与均值之比（换手率变异系数，衡量交易活跃度是否平稳而非脉冲式游资炒作），在剥离静态低换手因子（low_turn60）与市值后，是否对未来五日收益具有独立可交易预测价值？请设计静态换手均值作为竞争对照并检验真实成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-safe_div(rolling_std(turn, 60), rolling_mean(turn, 60)))`
- **反证表达式**：`rank(-rolling_mean(turn, 60))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.19% |
| `bt.beta` | 0.86310 |
| `bt.excess_0x` | -0.22% |
| `bt.excess_1x` | -2.79% |
| `bt.excess_2x` | -5.29% |
| `bt.ir` | -0.40550 |
| `bt.sharpe` | 0.31190 |
| `bt.turnover` | 10.09550 |
| `challenge.causal_high_vol_ic` | -0.02280 |
| `challenge.causal_low_vol_ic` | 0.06633 |
| `challenge.corr_log_float_mv` | 0.07820 |
| `challenge.corr_low_turn60` | 1.00000 |
| `challenge.corr_mom_230_20` | -0.09380 |
| `challenge.corr_ret5` | 0.03290 |
| `challenge.corr_rolling_beta60` | -0.52220 |
| `challenge.corr_vol10` | -0.48700 |
| `challenge.coverage` | 0.99370 |
| `challenge.daily_rank_autocorr` | 0.99970 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 0.34000 |
| `challenge.mean_ic` | 0.04432 |
| `challenge.nw_t10` | 2.48540 |
| `main.causal_high_vol_ic` | 0.01932 |
| `main.causal_low_vol_ic` | 0.02495 |
| `main.corr_log_float_mv` | 0.03250 |
| `main.corr_low_turn60` | 0.23960 |
| `main.corr_mom_230_20` | 0.02970 |
| `main.corr_ret5` | -0.02170 |
| `main.corr_rolling_beta60` | -0.15750 |
| `main.corr_vol10` | -0.17630 |
| `main.coverage` | 0.99370 |
| `main.daily_rank_autocorr` | 0.98780 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.10200 |
| `main.full_ic` | 0.00999 |
| `main.implied_turnover` | 4.93000 |
| `main.mean_ic` | 0.02356 |
| `main.nw_t10` | 2.60260 |
| `main.partial_ic` | 0.02106 |
| `main.partial_t` | 4.52100 |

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

- **[c1]**（置信度：`medium`）在中证500动态成分股中，中期换手率变异系数（60日滚动标准差与均值之比）越低，代表交易活跃度越平稳而非脉冲式游资炒作，未来五日收益越高；该二阶稳定性在剥离静态低换手水平与市值后仍具独立预测力，并优于单纯低换手均值的一阶解释。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：中证500动态成分股，2023-01-09至2025-12-23评估窗口，60日滚动窗口，日频截面排序 · 边界限制：该假设为研究起点，其可交易性需以扣费后超额与换手负担检验为准；本样本中成本后超额为负，假设的可交易部分未被支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项换手率变异系数因子的平均秩相关为正且NW t(10)显著为正，分期方向一致为正；在部分控制与完整控制（low_turn60与市值）后残差IC仍为正且t值显著，但完整控制残差IC的幅度明显小于原始IC，说明独立增量预测力存在但相对有限。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项因子在全样本与分期上的截面预测表现 · 边界限制：残差IC显著仅表明统计上的增量信息，不等同于可交易收益；完整控制后IC幅度收缩提示与静态低换手及市值的共线性吸收了部分信号。
- **[c3]**（置信度：`high`）主项因子与静态低换手因子存在正相关，与市值相关性较弱；其隐含换手显著高于静态低换手对照，且回测在0x、1x、2x成本下的超额均为负、IR为负，换手负担明显，程序化裁决为rejects，历史七门中成本门未通过。
  - 依据：`main.corr_low_turn60`、`main.corr_log_float_mv`、`main.implied_turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.turnover` · 适用范围：主项因子的成本敏感性与换手特征 · 边界限制：负超额与高换手表明该二阶稳定性信号在真实成本下不具备可交易性；不能据此推断其统计预测力不存在，只能说明净收益为负。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）静态低换手均值对照因子（rank(-rolling_mean(turn,60))）的平均秩相关为正且NW t(10)显著为正，反证语义判定为aligned（竞争对照方向符合预期），说明一阶低换手水平本身即具有显著预测力；主项与静态低换手正相关且完整控制后IC收缩，提示主项的部分预测力可能由静态低换手水平所共享，而非完全独立的二阶稳定性机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`main.full_ic` · 适用范围：主项与静态低换手对照的竞争性解释 · 边界限制：对照因子在2025分期方向转负，其稳定性弱于主项；竞争解释不能完全排除二阶稳定性的独立贡献，但削弱了“优于一阶解释”的强主张。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项因子隐含换手远高于对照因子，日频排序自相关虽高但换手负担重，导致在真实成本下超额为负；此外完整控制残差IC幅度较小，且对照因子在近期分期表现转弱，样本外稳健性存疑。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr`、`main.full_ic`、`bt.turnover` · 适用范围：因子可交易性与稳健性边界 · 边界限制：评估窗口有限且为单一市场板块，结论外推需谨慎；换手负担与成本假设对净超额影响显著。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在降低换手负担的方向上检验（如延长信号平滑窗口、设置换手缓冲或分批调仓），并在不同成本假设与更长样本外窗口下复核主项相对静态低换手对照的增量净收益。
  - 依据：`main.implied_turnover`、`bt.excess_1x`、`bt.excess_2x`、`main.full_ic` · 适用范围：后续验证设计 · 边界限制：属于研究建议，尚未执行，不能作为当前结论的证据。
