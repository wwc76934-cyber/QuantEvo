# 单日成交量变化率脉冲引发的换手成本侵蚀归因（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，基于成交股数变化（volume / rolling_mean(volume, 20) 或 delta(volume, 1)）构造的放量反转信号，请重点归因其在双周 0x 毛超额与 1x/2x 实盘成本之间的收益侵蚀结构，并检验中期平滑能否在保留预测方向的同时将换手率控制在可交易区间。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(volume, rolling_mean(volume, 20)), 60))`
- **反证表达式**：`neutral(-rolling_mean(safe_div(volume, rolling_mean(volume, 20)), 120))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 139 / 联合 139 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.95% |
| `bt.beta` | 1.02720 |
| `bt.excess_0x` | -0.65% |
| `bt.excess_1x` | -3.92% |
| `bt.excess_2x` | -7.07% |
| `bt.ir` | -0.59770 |
| `bt.sharpe` | 0.21680 |
| `bt.turnover` | 12.90650 |
| `challenge.causal_high_vol_ic` | 0.02515 |
| `challenge.causal_low_vol_ic` | 0.02524 |
| `challenge.corr_log_float_mv` | -0.01470 |
| `challenge.corr_low_turn60` | 0.17760 |
| `challenge.corr_mom_230_20` | -0.01380 |
| `challenge.corr_ret5` | -0.03160 |
| `challenge.corr_rolling_beta60` | -0.06380 |
| `challenge.corr_vol10` | -0.27420 |
| `challenge.coverage` | 0.98530 |
| `challenge.daily_rank_autocorr` | 0.99100 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 6.03000 |
| `challenge.mean_ic` | 0.02522 |
| `challenge.nw_t10` | 3.92170 |
| `main.causal_high_vol_ic` | 0.02485 |
| `main.causal_low_vol_ic` | 0.02175 |
| `main.corr_log_float_mv` | -0.01150 |
| `main.corr_low_turn60` | 0.08370 |
| `main.corr_mom_230_20` | 0.02460 |
| `main.corr_ret5` | -0.04930 |
| `main.corr_rolling_beta60` | -0.00440 |
| `main.corr_vol10` | -0.25200 |
| `main.coverage` | 0.98530 |
| `main.daily_rank_autocorr` | 0.98770 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.43900 |
| `main.full_ic` | 0.00692 |
| `main.implied_turnover` | 8.06000 |
| `main.mean_ic` | 0.02252 |
| `main.nw_t10` | 3.98740 |
| `main.partial_ic` | 0.02075 |
| `main.partial_t` | 4.05200 |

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

- **[c1]**（置信度：`medium`）放量反转信号的预测力主要来自中期成交活跃度相对常态的偏离，而非日度成交尖峰；将成交量相对水平做60日滚动平滑可在保留正向预测方向的同时显著降低双周换手率，使1x费后超额由负转正或大幅收窄侵蚀。
  - 依据：`main.mean_ic`、`main.nw_t10`、`bt.turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本，双周调仓 · 边界限制：该假设的中期平滑版本换手改善与费后超额修复尚未被程序化门禁确认；完整控制残差IC与1x/2x成本超额均未通过，不能视为已验证结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在样本内呈现正向预测方向：主项平均秩相关与NW t统计量均达到历史门禁阈值，且两个分期方向一致为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项60日平滑版本，动态中证500成分股，双周调仓 · 边界限制：仅反映秩相关方向与显著性，不包含成本与换手约束下的可交易性判断。
- **[c3]**（置信度：`high`）在完整控制变量回归后，主项残差IC明显低于原始平均秩相关，且完整控制残差t统计量未达到历史门禁阈值；部分控制残差IC及其t统计量则达到阈值。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项60日平滑版本，完整控制与部分控制残差检验 · 边界限制：残差IC下降说明预测力对控制变量存在暴露，但不足以单独判定具体归因机制。
- **[c4]**（置信度：`high`）主项双周换手率处于较高水平，0x毛超额为负，1x与2x成本下超额进一步恶化，且IR为负；程序化门禁裁决为rejects，完整控制残差与1x/2x成本超额两项未通过。
  - 依据：`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir` · 适用范围：主项60日平滑版本，双周调仓，1x/2x成本情景 · 边界限制：该事实仅描述主项在给定成本与换手结构下的表现，不能外推至其他平滑窗口或调仓频率。
- **[c5]**（置信度：`high`）120日平滑对照版本的换手率低于主项60日平滑版本，且其平均秩相关与NW t统计量均高于主项；对照语义判定为方向一致的正向稳健性检验。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.implied_turnover`、`main.implied_turnover` · 适用范围：主项60日与对照120日平滑版本的换手与预测力对比 · 边界限制：对照版本换手下降与预测力提升支持中期平滑方向，但对照语义为稳健性检验，不替代主项门禁通过结论。

### 竞争解释与反证分析

- **[c6]**（置信度：`medium`）主项预测力可能部分来自对低换手、低波动等风格暴露的间接承载，而非纯粹的成交活跃度偏离；完整控制后残差IC下降与对照版本在低换手相关暴露上的差异，均与这一替代解释相容。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`challenge.corr_low_turn60`、`challenge.corr_vol10`、`main.full_ic` · 适用范围：主项与对照版本对低换手、低波动暴露的相关性及残差IC · 边界限制：相关性证据不能确定因果归属；反证语义仅支持稳健性方向，不能排除风格暴露与成交活跃度偏离共同作用。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）本研究的程序化裁决为rejects，完整控制残差IC与1x/2x成本超额两项门禁未通过；因此不能声称信号在实盘成本下具备可交易的正超额，也不能将中期平滑的换手改善等同于费后收益修复已被证实。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：主项60日平滑版本，双周调仓，1x/2x成本情景 · 边界限制：结论受样本窗口、动态成分股与成本假设约束；换手与成本侵蚀结构需在更宽平滑窗口与不同调仓频率下进一步检验。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）后续应在保持预测方向的前提下，系统比较不同滚动平滑窗口与调仓频率组合的换手率、1x/2x费后超额及完整控制残差IC，以检验中期平滑能否在可交易换手区间内修复费后收益。
  - 依据：`main.implied_turnover`、`challenge.implied_turnover`、`bt.turnover`、`bt.excess_1x`、`bt.excess_2x`、`main.full_ic` · 适用范围：动态中证500成分股，双周及可替代调仓频率，多平滑窗口 · 边界限制：该检验为前瞻性设计，当前证据仅提供方向性线索，不能预先保证费后超额转正。
